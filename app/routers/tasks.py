from datetime import date
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Task, Subject, User, TaskStatus, TaskPriority
from app.schemas import TaskCreate, TaskUpdate, TaskResponse
from app.auth import get_current_user

router = APIRouter(prefix="/tasks", tags=["Tarefas"])


def _verify_subject_ownership(db: Session, subject_id: int, user_id: int) -> Subject:
    subject = (
        db.query(Subject)
        .filter(Subject.id == subject_id, Subject.user_id == user_id)
        .first()
    )
    if not subject:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Disciplina não encontrada ou não pertence ao usuário.",
        )
    return subject


@router.post("/", response_model=TaskResponse, status_code=status.HTTP_201_CREATED)
def create_task(
    task_in: TaskCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _verify_subject_ownership(db, task_in.subject_id, current_user.id)
    task = Task(
        titulo=task_in.titulo,
        descricao=task_in.descricao,
        prazo=task_in.prazo,
        status=task_in.status.value,
        prioridade=task_in.prioridade.value,
        subject_id=task_in.subject_id,
    )
    db.add(task)
    db.commit()
    db.refresh(task)
    return task


@router.get("/", response_model=List[TaskResponse])
def list_tasks(
    status_filter: Optional[TaskStatus] = Query(None, alias="status", description="Filtrar por status"),
    prioridade: Optional[TaskPriority] = Query(None, description="Filtrar por prioridade"),
    prazo_ate: Optional[date] = Query(None, description="Tarefas com prazo até esta data (YYYY-MM-DD)"),
    subject_id: Optional[int] = Query(None, description="Filtrar por disciplina"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # Ordena por prazo mais próximo primeiro (foco no que precisa ser feito antes)
    query = (
        db.query(Task)
        .join(Subject)
        .filter(Subject.user_id == current_user.id)
    )

    if status_filter:
        query = query.filter(Task.status == status_filter.value)
    if prioridade:
        query = query.filter(Task.prioridade == prioridade.value)
    if prazo_ate:
        query = query.filter(Task.prazo <= prazo_ate)
    if subject_id:
        query = query.filter(Task.subject_id == subject_id)

    return query.order_by(Task.prazo.asc()).all()


@router.get("/{task_id}", response_model=TaskResponse)
def get_task(
    task_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    task = (
        db.query(Task)
        .join(Subject)
        .filter(Task.id == task_id, Subject.user_id == current_user.id)
        .first()
    )
    if not task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tarefa não encontrada.")
    return task


@router.put("/{task_id}", response_model=TaskResponse)
def update_task(
    task_id: int,
    task_in: TaskUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    task = (
        db.query(Task)
        .join(Subject)
        .filter(Task.id == task_id, Subject.user_id == current_user.id)
        .first()
    )
    if not task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tarefa não encontrada.")

    update_data = task_in.model_dump(exclude_unset=True)
    if "subject_id" in update_data:
        _verify_subject_ownership(db, update_data["subject_id"], current_user.id)
    if "status" in update_data and update_data["status"] is not None:
        update_data["status"] = update_data["status"].value
    if "prioridade" in update_data and update_data["prioridade"] is not None:
        update_data["prioridade"] = update_data["prioridade"].value

    for field, value in update_data.items():
        setattr(task, field, value)

    db.commit()
    db.refresh(task)
    return task


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(
    task_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    task = (
        db.query(Task)
        .join(Subject)
        .filter(Task.id == task_id, Subject.user_id == current_user.id)
        .first()
    )
    if not task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tarefa não encontrada.")

    db.delete(task)
    db.commit()
    return None
