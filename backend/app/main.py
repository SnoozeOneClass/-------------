"""FastAPI entrypoint for the refactored backend."""

from __future__ import annotations

import sys
from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from loguru import logger

BACKEND_DIR = Path(__file__).parent.parent
PROJECT_ROOT = BACKEND_DIR.parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from app.api import chat, feedback, knowledge_base, pinn, sessions  # noqa: E402
from app.core.config import settings  # noqa: E402
from app.core.database import init_db  # noqa: E402


@asynccontextmanager
async def lifespan(_: FastAPI):
    logger.info("Starting API service: {} {}", settings.APP_NAME, settings.APP_VERSION)
    if settings.DATABASE_URL.startswith("sqlite:///./"):
        db_dir = (BACKEND_DIR / settings.DATABASE_URL.replace("sqlite:///./", "")).parent
        db_dir.mkdir(parents=True, exist_ok=True)
    try:
        await init_db()
    except Exception as exc:  # noqa: BLE001
        logger.warning("Database initialization skipped: {}", exc)
    yield
    logger.info("API service stopped")


app = FastAPI(
    title=settings.APP_NAME,
    description=settings.APP_DESCRIPTION,
    version=settings.APP_VERSION,
    lifespan=lifespan,
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(chat.router, prefix="/api/chat", tags=["chat"])
app.include_router(sessions.router, prefix="/api/sessions", tags=["sessions"])
app.include_router(knowledge_base.router, prefix="/api/kb", tags=["knowledge-base"])
app.include_router(pinn.router, prefix="/api/pinn", tags=["pinn"])
app.include_router(feedback.router, prefix="/api/feedback", tags=["feedback"])


@app.get("/")
async def root():
    return {
        "name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "docs_url": "/api/docs",
    }


@app.get("/api/health")
async def health_check():
    return {"status": "healthy", "timestamp": datetime.now().isoformat()}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
        log_level="info",
    )
