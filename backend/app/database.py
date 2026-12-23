import time
import logging

from sqlalchemy import create_engine, text
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from .config import settings

log = logging.getLogger("app.db")

engine = create_engine(
    settings.database_url,
    pool_pre_ping=True,
    pool_recycle=1800,
    echo=False,
)

SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


class Base(DeclarativeBase):
    pass


def wait_for_db(retries: int = 40, delay: float = 3.0) -> None:
    """容器启动时 MySQL 可能还没就绪，这里做重试。"""
    last_err: Exception | None = None
    for i in range(retries):
        try:
            with engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            return
        except Exception as exc:  # noqa: BLE001
            last_err = exc
            log.warning("数据库尚未就绪 (%s/%s): %s", i + 1, retries, exc)
            time.sleep(delay)
    raise RuntimeError(f"数据库连接失败: {last_err}")


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
