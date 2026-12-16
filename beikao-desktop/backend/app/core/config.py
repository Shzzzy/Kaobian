"""全局配置：所有路径基于本机，API Key 不写入前端。"""
from __future__ import annotations

import os
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # 应用
    APP_NAME: str = "备考学习历程工具"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = True

    # 数据目录（可用环境变量覆盖，便于打包后指向用户目录）
    DATA_DIR: Path = Path(__file__).resolve().parents[2] / "data"
    DB_FILENAME: str = "beikao.db"

    @property
    def DB_PATH(self) -> Path:
        return self.DATA_DIR / self.DB_FILENAME

    # 备份目录
    @property
    def BACKUP_DIR(self) -> Path:
        return self.DATA_DIR / "backups"

    # AI：OpenAI 兼容接口（国内厂商 DeepSeek / 通义 / 智谱 / Kimi / 豆包 等）
    # 这些值仅存在于后端环境变量 / 本地配置，绝不下发前端
    AI_BASE_URL: str = "https://api.deepseek.com/v1"
    AI_MODEL: str = "deepseek-chat"
    AI_API_KEY: str = ""
    AI_TEMPERATURE: float = 0.3
    AI_TIMEOUT: int = 60

    # 服务端
    HOST: str = "127.0.0.1"
    PORT: int = 8766

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )


settings = Settings()

# 确保目录存在
settings.DATA_DIR.mkdir(parents=True, exist_ok=True)
settings.BACKUP_DIR.mkdir(parents=True, exist_ok=True)
