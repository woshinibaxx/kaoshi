"""应用配置：全部来自环境变量，便于 Docker / 本地共用同一份代码。"""
import os
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv

# 本地开发读取 backend/.env；容器里由 compose 注入环境变量
load_dotenv(Path(__file__).resolve().parent.parent / ".env")


class Settings:
    def __init__(self) -> None:
        self.app_name = "DeepSeek Chat API"
        self.database_url = os.getenv(
            "DATABASE_URL",
            "mysql+pymysql://root:root@127.0.0.1:3306/deepseek_chat?charset=utf8mb4",
        )
        self.jwt_secret = os.getenv("JWT_SECRET", "dev-secret-change-me")
        self.jwt_algorithm = "HS256"
        self.jwt_expire_minutes = int(os.getenv("JWT_EXPIRE_MINUTES", "10080"))  # 7 天
        self.cors_origins = os.getenv(
            "CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173,http://localhost:8080"
        ).split(",")

        # 上游大模型
        self.deepseek_api_key = os.getenv("DEEPSEEK_API_KEY", "").strip()
        self.deepseek_base_url = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com").rstrip("/")
        self.request_timeout = float(os.getenv("DEEPSEEK_TIMEOUT", "180"))
        # 上游真实模型名（中转站与官方命名不同，用环境变量切换）
        self.model_flash = os.getenv("DEEPSEEK_MODEL_FLASH", "deepseek-v4-flash")
        self.model_pro = os.getenv("DEEPSEEK_MODEL_PRO", "deepseek-v4-pro")
        self.thinking_style = os.getenv("DEEPSEEK_THINKING_STYLE", "thinking")  # thinking | none

        # 联网搜索
        self.search_enabled = os.getenv("SEARCH_ENABLED", "1") == "1"
        self.search_top_k = int(os.getenv("SEARCH_TOP_K", "4"))
        self.search_timeout = float(os.getenv("SEARCH_TIMEOUT", "8"))

    @property
    def mock_mode(self) -> bool:
        """没有配置 API Key 时走内置模拟流，保证 UI / 联调可用。"""
        return not self.deepseek_api_key


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
