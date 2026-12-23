"""DeepSeek 上游对接：模型注册表 + 流式生成 + 无 Key 时的模拟流。"""
import asyncio
import json
import logging
from collections.abc import AsyncIterator

import httpx

from ..config import settings
from ..schemas import ModelInfo, SearchResult

log = logging.getLogger("app.deepseek")

# 逻辑模型 → 上游模型。前端只认识逻辑 id，避免把上游名字写死到界面。
MODELS = [
    ModelInfo(id="flash", name="DeepSeek-V4-Flash", desc="轻快响应，适合日常问答", supports_thinking=True),
    ModelInfo(id="v4-pro", name="DeepSeek-V4-Pro", desc="更强推理，适合复杂任务", supports_thinking=True),
]
_MODEL_INDEX = {m.id: m for m in MODELS}

SYSTEM_PROMPT = (
    "你是 DeepSeek，一个由深度求索公司创造的 AI 助手。"
    "回答要准确、简洁、有条理，涉及代码与表格时使用 Markdown 语法。"
)

_WEEKDAYS = ["星期一", "星期二", "星期三", "星期四", "星期五", "星期六", "星期日"]


def _now_context() -> str:
    """把服务器当前时间注入系统提示，避免模型把日期答成训练截止时间。"""
    from datetime import datetime
    from zoneinfo import ZoneInfo

    try:
        now = datetime.now(ZoneInfo("Asia/Shanghai"))
    except Exception:  # noqa: BLE001
        from datetime import timezone, timedelta

        now = datetime.now(timezone(timedelta(hours=8)))
    return (
        f"当前时间：{now.year}年{now.month}月{now.day}日 "
        f"{_WEEKDAYS[now.weekday()]} {now:%H:%M}（北京时间 UTC+8）。"
        "用户询问今天几号、星期几或涉及时效性的问题时，必须以这个时间为准，"
        "不要使用你的训练知识截止日期作答。"
    )


def get_model(model_id: str) -> ModelInfo:
    return _MODEL_INDEX.get(model_id, MODELS[0])


def _upstream(model_id: str, thinking: bool) -> str:
    """逻辑模型 → 上游模型名（默认对接 amr-link 中转站，可用环境变量改回官方命名）。"""
    return settings.model_pro if model_id == "v4-pro" else settings.model_flash


def _thinking_param(thinking: bool) -> dict:
    """中转站用 OpenAI 兼容的 thinking 开关控制深度思考。"""
    if settings.thinking_style == "none":
        return {}
    return {"thinking": {"type": "enabled" if thinking else "disabled"}}


def build_messages(
    history: list[dict],
    user_content: str,
    search_results: list[SearchResult],
) -> list[dict]:
    msgs: list[dict] = [
        {"role": "system", "content": SYSTEM_PROMPT + "\n\n" + _now_context()}
    ]
    if search_results:
        refs = "\n".join(
            f"[{i + 1}] {r.title}\n链接：{r.url}\n摘要：{r.snippet}" for i, r in enumerate(search_results)
        )
        msgs.append(
            {
                "role": "system",
                "content": (
                    "下面是刚刚联网检索到的资料，请优先依据资料回答，并在正文中用 [1][2] 形式标注引用；"
                    "资料不足时明确说明。\n\n" + refs
                ),
            }
        )
    msgs.extend(history)
    msgs.append({"role": "user", "content": user_content})
    return msgs


async def stream_completion(
    model_id: str,
    thinking: bool,
    messages: list[dict],
) -> AsyncIterator[tuple[str, str]]:
    """产出 (kind, text)，kind ∈ {reasoning, delta}。"""
    if settings.mock_mode:
        async for item in _mock_stream(thinking, messages[-1]["content"]):
            yield item
        return

    payload = {
        "model": _upstream(model_id, thinking),
        "messages": messages,
        "stream": True,
        "temperature": 0.7,
        **_thinking_param(thinking),
    }
    headers = {
        "Authorization": f"Bearer {settings.deepseek_api_key}",
        "Content-Type": "application/json",
        "Accept": "text/event-stream",
    }
    timeout = httpx.Timeout(settings.request_timeout, connect=15)
    url = f"{settings.deepseek_base_url}/chat/completions"

    # 上游偶发抖动时重试一次（此刻还没向前端输出任何内容，重试是安全的）
    resp_cm = None
    last_exc: Exception | None = None
    for attempt in (1, 2):
        client = httpx.AsyncClient(timeout=timeout)
        try:
            resp_cm = client.stream("POST", url, json=payload, headers=headers)
            resp = await resp_cm.__aenter__()
            break
        except (httpx.ConnectError, httpx.ConnectTimeout) as exc:
            last_exc = exc
            await client.aclose()
            if attempt == 1:
                await asyncio.sleep(1.0)
                continue
            raise RuntimeError(
                f"连接不上模型服务（{settings.deepseek_base_url}），请检查网络或稍后重试"
            ) from exc

    try:
        if resp_cm is None or last_exc is not None:
            raise last_exc or RuntimeError("上游连接失败")
        if resp.status_code >= 400:
            body = (await resp.aread()).decode(errors="ignore")
            raise RuntimeError(_friendly_status(resp.status_code, body))
        async for line in resp.aiter_lines():
            if not line or not line.startswith("data:"):
                continue
            data = line[5:].strip()
            if data == "[DONE]":
                break
            try:
                chunk = json.loads(data)
            except json.JSONDecodeError:
                continue
            choices = chunk.get("choices") or []
            if not choices:
                continue
            delta = choices[0].get("delta") or {}
            if delta.get("reasoning_content"):
                yield ("reasoning", delta["reasoning_content"])
            if delta.get("content"):
                yield ("delta", delta["content"])
    except httpx.ReadTimeout as exc:
        raise RuntimeError("模型响应超时，请重试或换用更快的模型") from exc
    finally:
        await resp_cm.__aexit__(None, None, None)
        await client.aclose()


def _friendly_status(code: int, body: str) -> str:
    snippet = body.strip()[:200]
    table = {
        401: "API Key 无效或已过期",
        402: "账户余额不足",
        403: "无权限访问该模型",
        404: "模型或接口地址不存在（检查 DEEPSEEK_BASE_URL）",
        429: "请求过于频繁，已触发限流，请稍后重试",
        500: "上游服务内部错误",
        502: "上游网关错误",
        503: "上游服务暂不可用",
    }
    prefix = table.get(code, "上游请求失败")
    return f"{prefix}（HTTP {code}）：{snippet}"


async def _mock_stream(thinking: bool, question: str) -> AsyncIterator[tuple[str, str]]:
    """没有 API Key 时的本地模拟流，保证前端流式 / Markdown 渲染可验证。"""
    if thinking:
        chain = (
            f"用户的问题是「{question[:40]}」。\n"
            "1. 先判断问题类型：属于知识问答 / 代码 / 方案建议。\n"
            "2. 拆解要点，确认需要给出的结论与依据。\n"
            "3. 组织回答结构：结论先行，再补充步骤与示例。\n"
            "（当前为模拟思考过程，配置 DEEPSEEK_API_KEY 后将输出真实思维链）"
        )
        for i in range(0, len(chain), 6):
            await asyncio.sleep(0.02)
            yield ("reasoning", chain[i : i + 6])

    answer = (
        f"关于「{question[:40]}」，这里是 **模拟流式** 回答示例。\n\n"
        "## 要点\n"
        "1. 逐字返回，验证 SSE 增量渲染\n"
        "2. 支持 Markdown：`行内代码`、列表、表格\n\n"
        "| 能力 | 状态 |\n| --- | --- |\n| SSE 流式 | ✅ |\n| 深度思考 | ✅ |\n| 联网搜索 | ✅ |\n| 模型切换 | ✅ |\n\n"
        "```python\nasync def hello():\n    print('stream ok')\n```\n\n"
        "> 提示：在 `backend/.env` 填入 `DEEPSEEK_API_KEY` 即可切换真实模型。"
    )
    for i in range(0, len(answer), 5):
        await asyncio.sleep(0.015)
        yield ("delta", answer[i : i + 5])
