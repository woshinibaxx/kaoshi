import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError

from .config import settings
from .database import Base, engine, wait_for_db
from .routers import auth, chat, conversations

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("app")


@asynccontextmanager
async def lifespan(app: FastAPI):
    wait_for_db()
    Base.metadata.create_all(bind=engine)  # 简化版迁移：首次启动自动建表
    log.info("数据库就绪，模型模式=%s", "mock" if settings.mock_mode else "deepseek")
    yield


app = FastAPI(title=settings.app_name, version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in settings.cors_origins if o.strip()],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# routers 在各 feature 分支中逐步挂载
app.include_router(auth.router)
app.include_router(conversations.router)
app.include_router(chat.router)


@app.exception_handler(SQLAlchemyError)
async def db_error_handler(request, exc: SQLAlchemyError):
    log.exception("数据库异常")
    return JSONResponse(status_code=500, content={"detail": "数据库异常，请稍后再试"})


@app.get("/api/health")
def health():
    return {"status": "ok", "mock": settings.mock_mode}


@app.get("/")
def index():
    return {"service": settings.app_name, "docs": "/docs", "mock_mode": settings.mock_mode}
