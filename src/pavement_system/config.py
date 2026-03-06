"""系统配置"""
import os
from pathlib import Path
from dotenv import load_dotenv

# 加载环境变量 - 从项目根目录加载
BASE_DIR = Path(__file__).parent.parent.parent
ENV_FILE = BASE_DIR / ".env"
if ENV_FILE.exists():
    load_dotenv(ENV_FILE)
else:
    load_dotenv()  # 尝试从当前目录加载

# 基础路径
BASE_DIR = Path(__file__).parent.parent.parent
DATA_DIR = BASE_DIR / "data"
PDF_DIR = DATA_DIR / "raw" / "pdfs"
CHROMA_DIR = DATA_DIR / "vector_db"
FEEDBACK_DIR = DATA_DIR / "feedback"
CHAT_HISTORY_DIR = DATA_DIR / "chat_history"
MODEL_DIR = BASE_DIR / "models"

# 确保目录存在
CHROMA_DIR.mkdir(parents=True, exist_ok=True)
FEEDBACK_DIR.mkdir(parents=True, exist_ok=True)
CHAT_HISTORY_DIR.mkdir(parents=True, exist_ok=True)
MODEL_DIR.mkdir(parents=True, exist_ok=True)

# PINN模型配置
PINN_MODEL_PATH = os.getenv("PINN_MODEL_PATH", str(MODEL_DIR / "pinn_model.pth"))

# LLM配置
LLM_CONFIG = {
    "provider": os.getenv("DEFAULT_LLM_PROVIDER", "openai"),
    "model": os.getenv("DEFAULT_MODEL", "gpt-4"),
    "api_key": os.getenv("OPENAI_API_KEY") or os.getenv("ANTHROPIC_API_KEY"),
    "base_url": os.getenv("OPENAI_BASE_URL"),
}

# 向量模型配置
# 本地模型选项：
# - BAAI/bge-large-zh-v1.5 (~1.3GB, 精度高, 加载慢)
# - BAAI/bge-small-zh-v1.5 (~400MB, 速度快3倍, 精度略低)
# 在线 API 选项：
# - volcano - 使用火山引擎在线 API, 零本地加载
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "BAAI/bge-small-zh-v1.5")

# Embedding 客户端类型: "local" 或 "volcano"
EMBEDDING_CLIENT_TYPE = os.getenv("EMBEDDING_CLIENT_TYPE", "local")

# Chroma配置
CHROMA_CONFIG = {
    "persist_directory": str(CHROMA_DIR),
    "collection_name": "pavement_standards",
}

# 反馈配置
FEEDBACK_FILE = FEEDBACK_DIR / "feedback.json"

# 聊天历史配置
CHAT_HISTORY_FILE = CHAT_HISTORY_DIR / "chat_history.json"
