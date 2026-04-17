from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from ..models.base import get_db, SessionLocal
from ..models.models import Survey, Workspace, User
from ..schemas.schemas import SurveyOut, SurveyGenerateRequest
from ..core.auth import get_current_user
from ..services.survey_generator_service import SurveyGeneratorService
from typing import List

router = APIRouter(prefix="/api/surveys", tags=["surveys"])

@router.post("/generate", response_model=SurveyOut)
async def generate_survey(
    payload: SurveyGenerateRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    ws = db.query(Workspace).filter(Workspace.id == payload.workspace_id,
                                     Workspace.owner_id == current_user.id).first()
    if not ws:
        raise HTTPException(status_code=404, detail="Workspace not found")
    survey = Survey(workspace_id=payload.workspace_id,
                    title=payload.title or f"Literature Survey — {ws.name}",
                    status="pending")
    db.add(survey); db.commit(); db.refresh(survey)
    background_tasks.add_task(_run_survey, survey.id, payload.workspace_id)
    return survey

async def _run_survey(survey_id: str, workspace_id: str):
    db = SessionLocal()
    try:
        await SurveyGeneratorService().generate(survey_id, workspace_id, db)
    finally:
        db.close()

@router.get("", response_model=List[SurveyOut])
def list_surveys(workspace_id: str, db: Session = Depends(get_db),
                 current_user: User = Depends(get_current_user)):
    return db.query(Survey).filter(Survey.workspace_id == workspace_id).all()

@router.get("/{survey_id}", response_model=SurveyOut)
def get_survey(survey_id: str, db: Session = Depends(get_db),
               current_user: User = Depends(get_current_user)):
    s = db.query(Survey).filter(Survey.id == survey_id).first()
    if not s:
        raise HTTPException(status_code=404, detail="Survey not found")
    return s

@router.get("/{survey_id}/explain")
def explain_survey(survey_id: str, db: Session = Depends(get_db),
                   current_user: User = Depends(get_current_user)):
    s = db.query(Survey).filter(Survey.id == survey_id).first()
    if not s:
        raise HTTPException(status_code=404, detail="Survey not found")
    return {"survey_id": survey_id, "explainability": s.survey_json}

@router.post("/{survey_id}/cancel")
def cancel_survey(survey_id: str, db: Session = Depends(get_db),
                  current_user: User = Depends(get_current_user)):
    survey = db.query(Survey).filter(Survey.id == survey_id).first()
    if not survey:
        raise HTTPException(status_code=404, detail="Survey not found")
    if survey.status == "generating":
        survey.status = "cancelled"
        db.commit()
    return {"status": "cancelled", "survey_id": survey_id}