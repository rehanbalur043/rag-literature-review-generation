from fastapi import (APIRouter, Depends, HTTPException,
                     UploadFile, File, Form, BackgroundTasks)
from sqlalchemy.orm import Session
from ..models.base import get_db
from ..models.models import Document, Workspace, User
from ..schemas.schemas import DocumentOut
from ..core.auth import get_current_user
from ..services.ingestion_pipeline import run_ingestion
from typing import List
import shutil, os, logging

logger = logging.getLogger(__name__)

router     = APIRouter(prefix="/api/documents", tags=["documents"])
UPLOAD_DIR = os.getenv("UPLOAD_DIR", "./uploads")


@router.post("/upload", response_model=DocumentOut)
async def upload_document(
    background_tasks: BackgroundTasks,
    workspace_id: str = Form(...),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    ws = db.query(Workspace).filter(Workspace.id == workspace_id,
                                     Workspace.owner_id == current_user.id).first()
    if not ws:
        raise HTTPException(status_code=404, detail="Workspace not found")
    ext = file.filename.rsplit(".", 1)[-1].lower()
    if ext not in ("pdf", "docx", "txt", "md"):
        raise HTTPException(status_code=400, detail="Unsupported file type")
    os.makedirs(UPLOAD_DIR, exist_ok=True)
    file_path = os.path.join(UPLOAD_DIR, f"{workspace_id}_{file.filename}")
    with open(file_path, "wb") as f:
        shutil.copyfileobj(file.file, f)
    doc = Document(workspace_id=workspace_id, filename=file.filename,
                   file_type=ext, file_path=file_path, status="uploaded")
    db.add(doc); db.commit(); db.refresh(doc)
    background_tasks.add_task(run_ingestion, doc.id, file_path, ext)
    return doc


@router.get("", response_model=List[DocumentOut])
def list_documents(workspace_id: str, db: Session = Depends(get_db),
                   current_user: User = Depends(get_current_user)):
    ws = db.query(Workspace).filter(Workspace.id == workspace_id,
                                     Workspace.owner_id == current_user.id).first()
    if not ws:
        raise HTTPException(status_code=404, detail="Workspace not found")
    return db.query(Document).filter(Document.workspace_id == workspace_id).all()


@router.get("/{doc_id}", response_model=DocumentOut)
def get_document(doc_id: str, db: Session = Depends(get_db),
                 current_user: User = Depends(get_current_user)):
    doc = db.query(Document).filter(Document.id == doc_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    return doc


@router.delete("/{doc_id}")
def delete_document(
    doc_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    doc = db.query(Document).filter(Document.id == doc_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    # 1. Delete from vector DB
    try:
        from ..services.vector_index_service import VectorIndexService
        VectorIndexService().delete_document(doc_id)
    except Exception as e:
        logger.warning(f"Vector delete skipped: {e}")

    # 2. Manually delete DocumentSections first (child rows)
    try:
        from ..models.models import DocumentSection
        db.query(DocumentSection).filter(DocumentSection.document_id == doc_id).delete(synchronize_session=False)
        db.commit()
    except Exception as e:
        logger.warning(f"DocumentSection delete skipped: {e}")

    # 3. Delete document record
    db.delete(doc)
    db.commit()

    return {"status": "deleted", "doc_id": doc_id}