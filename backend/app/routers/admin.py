from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func
from ..models.base import get_db
from ..models.models import (Document, Survey, ChatMessage,
                              RetrievalTrace, EvaluationResult)
from ..schemas.schemas import AdminMetricsOut
from ..core.auth import get_current_user

router = APIRouter(prefix="/api/admin", tags=["admin"])

@router.get("/metrics", response_model=AdminMetricsOut)
def get_metrics(db: Session = Depends(get_db),
                current_user=Depends(get_current_user)):
    avg_g = db.query(func.avg(EvaluationResult.groundedness_score)).scalar() or 0.0
    return AdminMetricsOut(
        total_documents=db.query(Document).count(),
        total_chunks=int(db.query(func.sum(Document.chunk_count)).scalar() or 0),
        total_surveys=db.query(Survey).count(),
        total_chat_messages=db.query(ChatMessage).count(),
        total_retrieval_traces=db.query(RetrievalTrace).count(),
        avg_groundedness_score=round(float(avg_g), 3)
    )

@router.get("/retrieval-traces")
def get_traces(workspace_id: str, db: Session = Depends(get_db),
               current_user=Depends(get_current_user)):
    traces = (db.query(RetrievalTrace)
              .filter(RetrievalTrace.workspace_id == workspace_id)
              .order_by(RetrievalTrace.created_at.desc()).limit(50).all())
    return [{"id": t.id, "query_original": t.query_original,
             "query_rewritten": t.query_rewritten,
             "scores": t.scores, "latency_ms": t.latency_ms,
             "created_at": t.created_at} for t in traces]

@router.get("/documents/{doc_id}/chunks")
def get_doc_chunks(doc_id: str, db: Session = Depends(get_db),
                   current_user=Depends(get_current_user)):
    doc = db.query(Document).filter(Document.id == doc_id).first()
    if not doc:
        return {"error": "Document not found"}
    return {"doc_id": doc_id, "chunk_count": doc.chunk_count,
            "status": doc.status, "title": doc.title}