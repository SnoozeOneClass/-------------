"""Feedback APIs."""

from __future__ import annotations

from typing import Any, Dict, Optional

from fastapi import APIRouter
from pydantic import BaseModel, Field

from pavement_system.feedback.feedback_manager import get_feedback_manager

router = APIRouter()


class FeedbackRequest(BaseModel):
    query: str
    response: str
    rating: int = Field(ge=1, le=5)
    comment: Optional[str] = ""
    context: Optional[Dict[str, Any]] = None


@router.post("/")
async def submit_feedback(payload: FeedbackRequest) -> Dict[str, Any]:
    manager = get_feedback_manager()
    feedback_id = manager.add_feedback(
        query=payload.query,
        response=payload.response,
        rating=payload.rating,
        comment=payload.comment or "",
        context=payload.context or {},
    )
    return {"success": True, "feedbackId": feedback_id}


@router.get("/stats")
async def feedback_stats() -> Dict[str, Any]:
    manager = get_feedback_manager()
    return manager.get_feedback_stats()


@router.get("/high-quality")
async def get_high_quality_examples(min_rating: int = 4, limit: int = 5) -> Dict[str, Any]:
    """获取高质量示例，用于 few-shot prompting"""
    manager = get_feedback_manager()
    high_quality = manager.get_high_quality_feedback(min_rating=min_rating)

    # 按评分排序，取前 N 个
    sorted_examples = sorted(high_quality, key=lambda x: x["rating"], reverse=True)[:limit]

    # 格式化为 few-shot 示例
    examples = [
        {
            "query": item["query"],
            "response": item["response"],
            "rating": item["rating"],
            "reasons": item.get("context", {}).get("reasons", []),
        }
        for item in sorted_examples
    ]

    return {
        "total_high_quality": len(high_quality),
        "examples": examples,
        "min_rating": min_rating,
    }

