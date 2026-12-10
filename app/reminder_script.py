import os
import smtplib
from datetime import date
from email.message import EmailMessage
from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.models import Task, Subject, User, TaskStatus


def get_due_tasks_by_user(db: Session, target_date: date = None):
    if target_date is None:
        target_date = date.today()

    tasks = (
        db.query(Task)
        .join(Subject)
        .join(User)
        .filter(Task.prazo <= target_date, Task.status != TaskStatus.CONCLUIDA.value)
        .all()
    )

    grouped = {}
    for task in tasks:
        user = task.subject.owner
        grouped.setdefault(user, []).append(task)
    return grouped


def send_email_reminder(to_email: str, user_name: str, tasks: list) -> bool:
    smtp_host = os.getenv("SMTP_HOST")
    smtp_port = int(os.getenv("SMTP_PORT", "587"))
    smtp_user = os.getenv("SMTP_USER")
    smtp_pass = os.getenv("SMTP_PASS")

    lines = [f"Olá, {user_name}!
", "Você possui tarefas pendentes com prazo para hoje ou atrasadas:
"]
    for t in tasks:
        lines.append(f"- [{t.subject.nome}] {t.titulo} (Prazo: {t.prazo} | Prioridade: {t.prioridade})")
    lines.append("
Bons estudos!
Equipe TaskFlow")
    body = "
".join(lines)

    if not all([smtp_host, smtp_user, smtp_pass]):
        print(f"[SIMULAÇÃO DE E-MAIL] Para: {to_email}
Assunto: TaskFlow - Lembrete de Tarefas Pendentes
{body}
" + "-" * 40)
        return True

    msg = EmailMessage()
    msg["Subject"] = "TaskFlow - Lembrete de Tarefas Pendentes"
    msg["From"] = smtp_user
    msg["To"] = to_email
    msg.set_content(body)

    with smtplib.SMTP(smtp_host, smtp_port) as server:
        server.starttls()
        server.login(smtp_user, smtp_pass)
        server.send_message(msg)
    return True


def run_reminders(db: Session = None):
    close_db = False
    if db is None:
        db = SessionLocal()
        close_db = True

    try:
        grouped = get_due_tasks_by_user(db)
        sent_count = 0
        for user, tasks in grouped.items():
            if send_email_reminder(user.email, user.nome, tasks):
                sent_count += 1
        return sent_count
    finally:
        if close_db:
            db.close()


if __name__ == "__main__":
    total = run_reminders()
    print(f"Processo finalizado. Lembretes enviados/processados: {total}")
