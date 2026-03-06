"""Knowledge base lifecycle APIs."""

from __future__ import annotations

from typing import Any, Dict

from fastapi import APIRouter, HTTPException
from loguru import logger

from pavement_system.knowledge_base.kb_manager import KBManager

router = APIRouter()

_kb_manager: KBManager | None = None


def _get_manager() -> KBManager:
    global _kb_manager
    if _kb_manager is None:
        _kb_manager = KBManager()
    return _kb_manager


@router.get("/status")
async def get_status() -> Dict[str, Any]:
    manager = _get_manager()
    changes = manager.detect_changes()
    docs = manager.metadata.get("documents", {})

    return {
        "ready": len(docs) > 0,
        "documentCount": len(docs),
        "lastUpdate": manager.metadata.get("last_update"),
        "pendingChanges": {
            "added": len(changes["added"]),
            "modified": len(changes["modified"]),
            "removed": len(changes["removed"]),
        },
    }


@router.get("/documents")
async def get_documents() -> Dict[str, Any]:
    """获取知识库中的文档列表"""
    manager = _get_manager()
    docs = manager.metadata.get("documents", {})

    # 转换为列表格式，包含文件名和哈希值
    doc_list = [
        {
            "filename": filename,
            "hash": info.get("hash", ""),
            "size": info.get("size", 0),
        }
        for filename, info in docs.items()
    ]

    return {
        "documents": doc_list,
        "total": len(doc_list),
    }


@router.post("/update")
async def update_kb() -> Dict[str, Any]:
    manager = _get_manager()
    try:
        result = manager.update_knowledge_base(force_full_rebuild=False)
        return result
    except Exception as exc:  # noqa: BLE001
        logger.exception("Incremental KB update failed: {}", exc)
        raise HTTPException(status_code=500, detail=str(exc))


@router.post("/rebuild")
async def rebuild_kb() -> Dict[str, Any]:
    manager = _get_manager()
    try:
        result = manager.update_knowledge_base(force_full_rebuild=True)
        return result
    except Exception as exc:  # noqa: BLE001
        logger.exception("Full KB rebuild failed: {}", exc)
        raise HTTPException(status_code=500, detail=str(exc))

