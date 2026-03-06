"""Chat APIs backed by the legacy decision engine."""

from __future__ import annotations

import json
from datetime import datetime
from typing import Any, Dict, Generator, Optional

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from loguru import logger
from pydantic import BaseModel, ConfigDict, Field

from pavement_system.chat_history.chat_history_manager import get_chat_history_manager
from pavement_system.components.decision_engine import DecisionContext, DecisionEngine

router = APIRouter()

_decision_engine: Optional[DecisionEngine] = None


def _get_engine() -> DecisionEngine:
    global _decision_engine
    if _decision_engine is None:
        _decision_engine = DecisionEngine()
    return _decision_engine


class ChatRequest(BaseModel):
    message: str
    session_id: Optional[str] = Field(default=None, alias="sessionId")
    use_pinn: bool = Field(default=False, alias="usePinn")
    pinn_params: Optional[Dict[str, Any]] = Field(default=None, alias="pinnParams")
    use_few_shot: bool = Field(default=True, alias="useFewShot")

    model_config = ConfigDict(populate_by_name=True)


class ChatMessage(BaseModel):
    id: str
    role: str
    content: str
    timestamp: str


class ChatResponse(BaseModel):
    message: ChatMessage
    sessionId: str
    mode: str = "knowledge_only"
    pinnResult: Optional[Dict[str, Any]] = None


def _build_pinn_input(pinn_params: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    if not pinn_params:
        return {}

    c_values = pinn_params.get("c") or []
    if not isinstance(c_values, list):
        c_values = []

    default_distances = [0, 20, 40, 60, 80, 100, 120]
    points = [[d, float(c_values[idx])] for idx, d in enumerate(default_distances) if idx < len(c_values)]
    return {"deflection": {"data": points}}


def _run_decision(message: str, use_pinn: bool, pinn_params: Optional[Dict[str, Any]], use_few_shot: bool = True) -> Dict[str, Any]:
    engine = _get_engine()
    pinn_params = pinn_params or {}
    context = DecisionContext(
        query=message,
        user_provided_data=_build_pinn_input(pinn_params),
        request_pinn=use_pinn,
        G=pinn_params.get("G"),
        e2=pinn_params.get("e2"),
        h2=pinn_params.get("h2"),
        h1=pinn_params.get("h1"),
    )
    result = engine.make_decision(context, use_few_shot=use_few_shot)
    return {
        "response": result.response,
        "mode": result.mode.value,
        "pinn_result": result.pinn_result,
    }


def _fallback_response(message: str) -> Dict[str, Any]:
    return {
        "response": f"已收到问题：{message}\n\n当前模型或知识库暂不可用，请先检查配置后重试。",
        "mode": "knowledge_only",
        "pinn_result": None,
    }


@router.post("/", response_model=ChatResponse)
async def send_message(request: ChatRequest) -> ChatResponse:
    chm = get_chat_history_manager()

    session_id = request.session_id
    if session_id:
        if not chm.set_current_session(session_id):
            raise HTTPException(status_code=404, detail=f"Session not found: {session_id}")
    else:
        session = chm.create_session()
        session_id = session.session_id

    chm.add_message_to_current("user", request.message)

    try:
        decision = _run_decision(
            message=request.message,
            use_pinn=request.use_pinn,
            pinn_params=request.pinn_params,
            use_few_shot=request.use_few_shot,
        )
    except Exception as exc:  # noqa: BLE001
        logger.error("Decision engine failed, fallback to static response: {}", exc)
        decision = _fallback_response(request.message)

    assistant_msg = chm.add_message_to_current("assistant", decision["response"])
    if assistant_msg is None:
        raise HTTPException(status_code=500, detail="Failed to persist assistant message")

    return ChatResponse(
        message=ChatMessage(
            id=assistant_msg.message_id,
            role=assistant_msg.role,
            content=assistant_msg.content,
            timestamp=assistant_msg.timestamp,
        ),
        sessionId=session_id,
        mode=decision["mode"],
        pinnResult=decision["pinn_result"],
    )


def _iter_text_chunks(text: str, chunk_size: int = 20) -> Generator[str, None, None]:
    if not text:
        return
    for i in range(0, len(text), chunk_size):
        yield text[i : i + chunk_size]


@router.post("/stream")
async def send_message_stream(request: ChatRequest) -> StreamingResponse:
    async def event_stream():
        chm = get_chat_history_manager()
        session_id = request.session_id
        if session_id:
            if not chm.set_current_session(session_id):
                yield "data: " + json.dumps(
                    {"content": "", "done": True, "error": "Session not found"},
                    ensure_ascii=False,
                ) + "\n\n"
                return
        else:
            session_id = chm.create_session().session_id

        chm.add_message_to_current("user", request.message)

        try:
            decision = _run_decision(
                message=request.message,
                use_pinn=request.use_pinn,
                pinn_params=request.pinn_params,
                use_few_shot=request.use_few_shot,
            )
        except Exception as exc:  # noqa: BLE001
            logger.error("Decision engine failed in stream mode: {}", exc)
            decision = _fallback_response(request.message)

        full_text = decision["response"]
        for chunk in _iter_text_chunks(full_text):
            yield "data: " + json.dumps({"content": chunk, "done": False}, ensure_ascii=False) + "\n\n"

        chm.add_message_to_current("assistant", full_text)
        done_payload = {
            "content": "",
            "done": True,
            "sessionId": session_id,
            "mode": decision["mode"],
            "pinnResult": decision["pinn_result"],
            "timestamp": datetime.now().isoformat(),
        }
        yield "data: " + json.dumps(done_payload, ensure_ascii=False) + "\n\n"

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.get("/health")
async def chat_health() -> Dict[str, str]:
    return {"status": "healthy", "service": "chat"}
