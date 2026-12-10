from datetime import date, datetime
from typing import Optional
from pydantic import BaseModel, EmailStr, Field, ConfigDict
from app.models import TaskStatus, TaskPriority


# --- AUTH & USER ---
class UserCreate(BaseModel):
    nome: str = Field(..., min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(..., min_length=6)


class UserResponse(BaseModel):
    id: int
    nome: str
    email: EmailStr
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class Token(BaseModel):
    access_token: str
    token_type: str


# --- SUBJECT (DISCIPLINA) ---
class SubjectBase(BaseModel):
    nome: str = Field(..., min_length=2, max_length=120, examples=["Gestão de Projetos de Software"])
    codigo: Optional[str] = Field(None, max_length=20, examples=["GCC265"])
    professor: Optional[str] = Field(None, max_length=120)


class SubjectCreate(SubjectBase):
    pass


class SubjectUpdate(BaseModel):
    nome: Optional[str] = Field(None, min_length=2, max_length=120)
    codigo: Optional[str] = Field(None, max_length=20)
    professor: Optional[str] = Field(None, max_length=120)


class SubjectResponse(SubjectBase):
    id: int
    user_id: int

    model_config = ConfigDict(from_attributes=True)


# --- TASK (TAREFA) ---
class TaskBase(BaseModel):
    titulo: str = Field(..., min_length=2, max_length=150, examples=["Finalizar API FastAPI"])
    descricao: Optional[str] = None
    prazo: date
    status: TaskStatus = TaskStatus.PENDENTE
    prioridade: TaskPriority = TaskPriority.MEDIA
    subject_id: int


class TaskCreate(TaskBase):
    pass


class TaskUpdate(BaseModel):
    titulo: Optional[str] = Field(None, min_length=2, max_length=150)
    descricao: Optional[str] = None
    prazo: Optional[date] = None
    status: Optional[TaskStatus] = None
    prioridade: Optional[TaskPriority] = None
    subject_id: Optional[int] = None


class TaskResponse(TaskBase):
    id: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# --- STUDY SESSION (HORAS ESTUDADAS) ---
class StudySessionBase(BaseModel):
    minutos_estudados: int = Field(..., gt=0, le=1440, examples=[90])
    data_registro: date = Field(default_factory=date.today)
    observacao: Optional[str] = Field(None, max_length=255)
    subject_id: int


class StudySessionCreate(StudySessionBase):
    pass


class StudySessionResponse(StudySessionBase):
    id: int

    model_config = ConfigDict(from_attributes=True)


class StudySummaryResponse(BaseModel):
    subject_id: int
    disciplina: str
    total_minutos: int
    total_horas: float
