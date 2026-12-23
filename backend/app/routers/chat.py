import json
import logging
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy import select

from .. import models, schemas
from ..config import settings
from ..database import SessionLocal
from ..deps import get_current_user
from ..services import deepseek
from ..services.search import search_web

router = APIRouter(prefix="/api", tags=["chat"])
log = logging.getLogger("app.chat")

SSE_HEADERS = {
    "Cache-Control": "no-cache, no-transform",
    "Connection": "keep-alive",
    "X-Accel-Buffering": "no",  # 关掉 nginx 缓冲，保证逐字输出
}


def _sse(event: str, data: dict) -> str:
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


@router.get("/models", response_model=list[schemas.ModelInfo])
def list_models():
    return deepseek.MODELS


@router.post("/chat/stream")
async def chat_stream(payload: schemas.ChatIn, user: models.User = Depends(get_current_user)):
    if not payload.content.strip():
        raise HTTPException(400, "消息不能为空")

    model = deepseek.get_model(payload.model)
    if payload.thinking and not model.supports_thinking:
        raise HTTPException(400, f"{model.name} 不支持深度思考")

    async def generate():
        db = SessionLocal()
        try:
            # 1) 会话：不存在则服务端新建
            if payload.conversation_id:
                conv = db.get(models.Conversation, payload.conversation_id)
                if conv is None or conv.user_id != user.id:
                    yield _sse("error", {"message": "会话不存在"})
                    return
            else:
                conv = models.Conversation(
                    user_id=user.id, title=payload.content.strip()[:30] or "新对话"
                )
                db.add(conv)
                db.commit()
                db.refresh(conv)

            yield _sse("meta", {"conversation_id": conv.id, "title": conv.title})

            # 2) 历史上下文（最近 20 条）
            history_rows = db.scalars(
                select(models.Message)
                .where(models.Message.conversation_id == conv.id)
                .order_by(models.Message.id.desc())
                .limit(20)
            ).all()
            history = [
                {"role": m.role, "content": m.content} for m in reversed(history_rows) if m.content
            ]

            # 3) 落库用户消息
            db.add(models.Message(conversation_id=conv.id, role="user", content=payload.content))
            db.commit()

            # 4) 联网搜索
            search_results: list[schemas.SearchResult] = []
            if payload.web_search:
                try:
                    search_results = await search_web(payload.content)
                except Exception as exc:  # noqa: BLE001
                    log.warning("搜索失败: %s", exc)
                yield _sse(
                    "search",
                    {
                        "enabled": True,
                        "items": [r.model_dump() for r in search_results],
                        "message": "" if search_results else "未检索到可用结果，将直接回答",
                    },
                )

            messages = deepseek.build_messages(history, payload.content, search_results)

            # 5) 流式转发
            reasoning_buf: list[str] = []
            content_buf: list[str] = []
            error: str | None = None
            try:
                async for kind, text in deepseek.stream_completion(
                    payload.model, payload.thinking, messages
                ):
                    (reasoning_buf if kind == "reasoning" else content_buf).append(text)
                    yield _sse(kind, {"text": text})
            except Exception as exc:  # noqa: BLE001
                detail = str(exc).strip() or type(exc).__name__
                error = f"生成失败：{detail}"
                log.exception("流式生成异常")
                yield _sse("error", {"message": error})

            # 6) 落库助手消息
            assistant = models.Message(
                conversation_id=conv.id,
                role="assistant",
                content="".join(content_buf) or ("" if error else "（无输出）"),
                reasoning="".join(reasoning_buf),
                model=model.name,
                thinking=int(payload.thinking),
                web_search=int(payload.web_search),
            )
            db.add(assistant)
            conv.updated_at = datetime.now()
            db.commit()
            db.refresh(assistant)

            yield _sse(
                "done",
                {
                    "message_id": assistant.id,
                    "conversation_id": conv.id,
                    "title": conv.title,
                    "chars": len(assistant.content),
                    "error": error,
                },
            )
        finally:
            db.close()

    return StreamingResponse(generate(), media_type="text/event-stream", headers=SSE_HEADERS)
