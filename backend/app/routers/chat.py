from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from ..models.base import get_db
from ..models.models import ChatSession, ChatMessage, Workspace, User
from ..schemas.schemas import ChatQueryRequest, ChatMessageOut, ChatSessionOut
from ..core.auth import get_current_user
from ..services.chat_service import ChatService
from typing import List

router = APIRouter(prefix="/api/chat", tags=["chat"])

@router.post("/query", response_model=ChatMessageOut)
async def chat_query(
    payload: ChatQueryRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    ws = db.query(Workspace).filter(Workspace.id == payload.workspace_id,
                                     Workspace.owner_id == current_user.id).first()
    if not ws:
        raise HTTPException(status_code=404, detail="Workspace not found")
    if payload.session_id:
        session = db.query(ChatSession).filter(
            ChatSession.id == payload.session_id).first()
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")
    else:
        session = ChatSession(workspace_id=payload.workspace_id)
        db.add(session); db.commit(); db.refresh(session)
    db.add(ChatMessage(session_id=session.id, role="user", content=payload.question))
    db.commit()
    result = await ChatService().answer(question=payload.question,
                                        workspace_id=payload.workspace_id,
                                        session_id=session.id, db=db)
    asst = ChatMessage(
        session_id=session.id, role="assistant",
        content=result["answer"],
        citations=result.get("citations", []),
        retrieval_trace=result.get("retrieval_trace"),
        grounded=result.get("grounded", True),
        confidence_score=result.get("confidence_score", 0.0),
        insufficient_evidence=result.get("insufficient_evidence", False)
    )
    db.add(asst); db.commit(); db.refresh(asst)
    return asst

@router.get("/sessions", response_model=List[ChatSessionOut])
def list_sessions(workspace_id: str, db: Session = Depends(get_db),
                  current_user: User = Depends(get_current_user)):
    return db.query(ChatSession).filter(ChatSession.workspace_id == workspace_id).all()

@router.get("/sessions/{session_id}/messages", response_model=List[ChatMessageOut])
def get_messages(session_id: str, db: Session = Depends(get_db),
                 current_user: User = Depends(get_current_user)):
    return db.query(ChatMessage).filter(ChatMessage.session_id == session_id).all()