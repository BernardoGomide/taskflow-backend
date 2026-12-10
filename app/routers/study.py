from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import StudySession, Subject, User
from app.schemas import StudySessionCreate, StudySessionResponse, StudySummaryResponse
from app.auth import get_current_user

router = APIRouter(prefix="/study-sessions", tags=["Sessões de Estudo"])


@router.post("/", response_model=StudySessionResponse, status_code=status.HTTP_201_CREATED)
def log_study_session(
    session_in: StudySessionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    subject = (
        db.query(Subject)
        .filter(Subject.id == session_in.subject_id, Subject.user_id == current_user.id)
        .first()
    )
    if not subject:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Disciplina não encontrada ou não pertence ao usuário.",
        )

    session = StudySession(**session_in.model_dump())
    db.add(session)
    db.commit()
    db.refresh(session)
    return session


@router.get("/", response_model=List[StudySessionResponse])
def list_study_sessions(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return (
        db.query(StudySession)
        .join(Subject)
        .filter(Subject.user_id == current_user.id)
        .order_by(StudySession.data_registro.desc())
        .all()
    )


@router.get("/summary", response_model=List[StudySummaryResponse])
def get_study_summary(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    results = (
        db.query(
            Subject.id,
            Subject.nome,
            func.coalesce(func.sum(StudySession.minutos_estudados), 0).label("total_minutos"),
        )
        .outerjoin(StudySession, StudySession.subject_id == Subject.id)
        .filter(Subject.user_id == current_user.id)
        .group_by(Subject.id, Subject.nome)
        .all()
    )

    return [
        StudySummaryResponse(
            subject_id=row.id,
            disciplina=row.nome,
            total_minutos=row.total_minutos,
            total_horas=round(row.total_minutos / 60.0, 2),
        )
        for row in results
    ]
