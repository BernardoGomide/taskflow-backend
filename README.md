# TaskFlow Back-End (GCC265)

API REST desenvolvida em **Python + FastAPI** para ajudar estudantes universitários a organizarem sua rotina acadêmica (disciplinas, tarefas pendentes e sessões de estudo), contemplando todos os níveis do Pacto de Escopo:
- **MVP:** CRUD completo de disciplinas, tarefas e registros de estudo com SQLAlchemy + SQLite/PostgreSQL.
- **Esperado:** Autenticação de usuários com JWT (isolamento de dados por usuário), filtros de tarefas por data/status/prioridade e documentação interativa via Swagger (`/docs`).
- **Ambicioso:** Script automatizado de lembretes por e-mail para tarefas do dia/atrasadas e suíte de testes unitários e de integração com `pytest` (>70% de cobertura).

## Como executar localmente

1. Crie e ative o ambiente virtual:
```bash
python -m venv venv
source venv/bin/activate  # Linux/Mac
venv\Scripts\activate     # Windows
```

2. Instale as dependências:
```bash
pip install -r requirements.txt
```

3. Inicie o servidor:
```bash
uvicorn app.main:app --reload
```

4. Acesse a documentação interativa (Swagger UI):
- `http://127.0.0.1:8000/docs`

## Como rodar os testes e verificar cobertura

```bash
pytest --cov=app --cov-report=term-missing
```

## Como executar o script de lembretes por e-mail

```bash
python -m app.reminder_script
```
*(Por padrão, se as variáveis SMTP não estiverem configuradas, o script roda em modo simulação/log no terminal).*

## Deploy no Render

- **Build Command:** `pip install -r requirements.txt`
- **Start Command:** `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
- **Variáveis de Ambiente recomendadas:**
  - `DATABASE_URL`: URL do banco PostgreSQL (ou omita para usar SQLite local `sqlite:///./taskflow.db`)
  - `SECRET_KEY`: Chave secreta forte para assinatura dos tokens JWT
