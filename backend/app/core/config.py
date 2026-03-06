"""
应用配置
使用 Pydantic Settings 管理环境变量和配置
"""
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field
from typing import List


class Settings(BaseSettings):
    """
    应用配置类
    优先从环境变量读取，其次从 .env 文件读取
    """

    # 应用信息
    APP_NAME: str = Field(default="智能路面养护决策系统")
    APP_DESCRIPTION: str = Field(default="基于 PINN 物理神经网络的智能路面养护决策系统")
    APP_VERSION: str = Field(default="1.0.0")

    # 环境配置
    ENV: str = Field(default="development", pattern="^(development|testing|production)$")
    DEBUG: bool = Field(default=True)

    # 服务器配置
    HOST: str = Field(default="0.0.0.0")
    PORT: int = Field(default=8000)

    # CORS 配置
    ALLOWED_ORIGINS: List[str] = Field(default=["http://localhost:5173", "http://127.0.0.1:5173"])

    # 数据库配置
    DATABASE_URL: str = Field(default="sqlite:///./data/app.db")

    # API 密钥（可选）
    OPENAI_API_KEY: str = Field(default="", description="OpenAI API密钥")
    ANTHROPIC_API_KEY: str = Field(default="", description="Anthropic API密钥")

    # Pydantic V2 配置
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",  # 忽略未定义的环境变量
    )


# 创建设置实例
settings = Settings()

# 导出常用配置
APP_NAME = settings.APP_NAME
APP_DESCRIPTION = settings.APP_DESCRIPTION
APP_VERSION = settings.APP_VERSION
DEBUG = settings.DEBUG
HOST = settings.HOST
PORT = settings.PORT
