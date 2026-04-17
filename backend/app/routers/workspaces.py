from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from ..models.base import get_db
from ..models.models import Workspace, User
from ..schemas.schemas import WorkspaceCreate, WorkspaceOut
from ..core.auth import get_current_user
from typing import List

router = APIRouter(prefix="/api/workspaces", tags=["workspaces"])

@router.post("", response_model=WorkspaceOut)
def create_workspace(payload: WorkspaceCreate, db: Session = Depends(get_db),
                     current_user: User = Depends(get_current_user)):
    ws = Workspace(owner_id=current_user.id, name=payload.name,
                   description=payload.description)
    db.add(ws); db.commit(); db.refresh(ws)
    return ws

@router.get("", response_model=List[WorkspaceOut])
def list_workspaces(db: Session = Depends(get_db),
                    current_user: User = Depends(get_current_user)):
    return db.query(Workspace).filter(Workspace.owner_id == current_user.id).all()

@router.get("/{workspace_id}", response_model=WorkspaceOut)
def get_workspace(workspace_id: str, db: Session = Depends(get_db),
                  current_user: User = Depends(get_current_user)):
    ws = db.query(Workspace).filter(Workspace.id == workspace_id,
                                     Workspace.owner_id == current_user.id).first()
    if not ws:
        raise HTTPException(status_code=404, detail="Workspace not found")
    return ws

@router.delete("/{workspace_id}")
def delete_workspace(workspace_id: str, db: Session = Depends(get_db),
                     current_user: User = Depends(get_current_user)):
    ws = db.query(Workspace).filter(Workspace.id == workspace_id,
                                     Workspace.owner_id == current_user.id).first()
    if not ws:
        raise HTTPException(status_code=404, detail="Workspace not found")
    db.delete(ws); db.commit()
    return {"detail": "Workspace deleted"}