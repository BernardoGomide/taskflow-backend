from fastapi import FastAPI
from app.database import engine, Base
from app.routers import auth, subjects, tasks, study

# Cria as tabelas automaticamente ao iniciar
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="TaskFlow Back-End API",
    description="API REST para organização da rotina acadêmica (Disciplinas, Tarefas e Horas Estudadas) - GCC265 UFLA.",
    version="1.0.0",
)

app.include_router(auth.router)
app.include_router(subjects.router)
app.include_router(tasks.router)
app.include_router(study.router)


@app.get("/", tags=["Health Check"])
def root():
    return {
        "projeto": "TaskFlow Back-End",
        "status": "online",
        "documentacao": "/docs",
    }
