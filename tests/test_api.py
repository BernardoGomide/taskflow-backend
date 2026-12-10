from datetime import date, timedelta
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.main import app
from app.database import Base, get_db
from app.reminder_script import run_reminders

SQLALCHEMY_TEST_DATABASE_URL = "sqlite:///./test_taskflow.db"
engine = create_engine(SQLALCHEMY_TEST_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db


@pytest.fixture(autouse=True)
def setup_database():
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


client = TestClient(app)


def register_and_login(nome: str, email: str, password: str = "senha123") -> dict:
    client.post("/auth/register", json={"nome": nome, "email": email, "password": password})
    res = client.post("/auth/login", data={"username": email, "password": password})
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_health_check():
    res = client.get("/")
    assert res.status_code == 200
    assert res.json()["status"] == "online"


def test_auth_flow_and_duplicate_email():
    res1 = client.post("/auth/register", json={"nome": "Bernardo", "email": "bernardo@ufla.br", "password": "senha123"})
    assert res1.status_code == 201

    res_dup = client.post("/auth/register", json={"nome": "Bernardo", "email": "bernardo@ufla.br", "password": "senha123"})
    assert res_dup.status_code == 400

    res_fail = client.post("/auth/login", data={"username": "bernardo@ufla.br", "password": "errada"})
    assert res_fail.status_code == 401

    headers = register_and_login("Bernardo", "bernardo@ufla.br")
    me = client.get("/auth/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["email"] == "bernardo@ufla.br"


def test_user_isolation_jwt():
    headers_a = register_and_login("Usuario A", "a@ufla.br")
    headers_b = register_and_login("Usuario B", "b@ufla.br")

    # Usuário A cria disciplina e tarefa
    sub_res = client.post("/subjects/", json={"nome": "GCC265", "codigo": "GCC265"}, headers=headers_a)
    assert sub_res.status_code == 201
    sub_id = sub_res.json()["id"]

    task_res = client.post(
        "/tasks/",
        json={"titulo": "Entregar MVP", "prazo": str(date.today()), "subject_id": sub_id},
        headers=headers_a,
    )
    assert task_res.status_code == 201
    task_id = task_res.json()["id"]

    # Usuário B não pode ver nem alterar recursos do Usuário A
    assert client.get("/subjects/", headers=headers_b).json() == []
    assert client.get(f"/subjects/{sub_id}", headers=headers_b).status_code == 404
    assert client.get(f"/tasks/{task_id}", headers=headers_b).status_code == 404
    assert client.put(f"/tasks/{task_id}", json={"titulo": "Hack"}, headers=headers_b).status_code == 404
    assert client.delete(f"/tasks/{task_id}", headers=headers_b).status_code == 404


def test_crud_tasks_filters_and_study_sessions():
    headers = register_and_login("Estudante", "est@ufla.br")
    sub = client.post("/subjects/", json={"nome": "Estrutura de Dados", "codigo": "GCC216"}, headers=headers).json()
    sub_id = sub["id"]

    hoje = date.today()
    amanha = hoje + timedelta(days=1)

    t1 = client.post(
        "/tasks/",
        json={"titulo": "Estudar Árvore AVL", "prazo": str(hoje), "prioridade": "alta", "subject_id": sub_id},
        headers=headers,
    ).json()
    t2 = client.post(
        "/tasks/",
        json={"titulo": "Lista Ponteiros", "prazo": str(amanha), "prioridade": "baixa", "subject_id": sub_id},
        headers=headers,
    ).json()

    # Filtro por prioridade
    filtered = client.get("/tasks/?prioridade=alta", headers=headers).json()
    assert len(filtered) == 1
    assert filtered[0]["id"] == t1["id"]

    # Atualização de tarefa
    upd = client.put(f"/tasks/{t1['id']}", json={"status": "concluida"}, headers=headers)
    assert upd.status_code == 200
    assert upd.json()["status"] == "concluida"

    # Sessão de estudo e resumo
    s1 = client.post("/study-sessions/", json={"minutos_estudados": 120, "subject_id": sub_id}, headers=headers)
    assert s1.status_code == 201

    summary = client.get("/study-sessions/summary", headers=headers).json()
    assert len(summary) == 1
    assert summary[0]["total_minutos"] == 120
    assert summary[0]["total_horas"] == 2.0

    # Deletar tarefa
    del_res = client.delete(f"/tasks/{t2['id']}", headers=headers)
    assert del_res.status_code == 204


def test_reminder_script():
    headers = register_and_login("Aluno Alerta", "alerta@ufla.br")
    sub = client.post("/subjects/", json={"nome": "Cálculo I"}, headers=headers).json()
    client.post(
        "/tasks/",
        json={"titulo": "Prova P1", "prazo": str(date.today()), "subject_id": sub["id"]},
        headers=headers,
    )

    db = TestingSessionLocal()
    try:
        sent = run_reminders(db)
        assert sent == 1
    finally:
        db.close()
