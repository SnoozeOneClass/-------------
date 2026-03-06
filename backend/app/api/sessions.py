"""Session management APIs."""

from __future__ import annotations

from typing import List

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from pavement_system.chat_history.chat_history_manager import ChatSession, get_chat_history_manager

router = APIRouter()


class MessageDTO(BaseModel):
    id: str
    role: str
    content: str
    timestamp: str


class SessionDTO(BaseModel):
    id: str
    title: str
    createdAt: str
    updatedAt: str
    messages: List[MessageDTO]


class CreateSessionRequest(BaseModel):
    title: str = "新对话"


class UpdateTitleRequest(BaseModel):
    title: str


def _to_dto(session: ChatSession) -> SessionDTO:
    return SessionDTO(
        id=session.session_id,
        title=session.title,
        createdAt=session.created_at,
        updatedAt=session.updated_at,
        messages=[
            MessageDTO(
                id=msg.message_id,
                role=msg.role,
                content=msg.content,
                timestamp=msg.timestamp,
            )
            for msg in session.messages
        ],
    )


@router.get("/", response_model=List[SessionDTO])
async def list_sessions() -> List[SessionDTO]:
    chm = get_chat_history_manager()
    return [_to_dto(s) for s in chm.get_all_sessions()]


@router.post("/", response_model=SessionDTO)
async def create_session(payload: CreateSessionRequest) -> SessionDTO:
    chm = get_chat_history_manager()
    session = chm.create_session(title=payload.title)
    return _to_dto(session)


@router.get("/{session_id}", response_model=SessionDTO)
async def get_session(session_id: str) -> SessionDTO:
    chm = get_chat_history_manager()
    session = chm.get_session(session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Session not found")
    return _to_dto(session)


@router.delete("/{session_id}")
async def delete_session(session_id: str) -> dict:
    chm = get_chat_history_manager()
    ok = chm.delete_session(session_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Session not found")
    return {"success": True}


@router.put("/{session_id}/title")
async def update_title(session_id: str, payload: UpdateTitleRequest) -> dict:
    chm = get_chat_history_manager()
    session = chm.get_session(session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Session not found")

    session.title = payload.title
    chm.save_history()
    return {"success": True}
