"""Lógica de negocio de las estadísticas agregadas (GET /stats). Mismo principio que
task_tools.py/event_tools.py/goal_tools.py -- separada de main.py aunque, a diferencia
de esos módulos, no hay tool de function calling ni endpoint distinto a /stats que la
necesite todavía; se mantiene en su propio módulo igualmente por consistencia con el
resto del código y porque main.py ya está bastante cargado de endpoints."""

from datetime import date, datetime, timedelta, timezone

from sqlalchemy import func
from sqlalchemy.orm import Session

from models import Event, Goal, Task, User
from schemas import EventStats, GoalStats, Priority, StatsOut, TaskStats, TaskStatus

# Claves siempre presentes en by_status/by_priority, incluso en 0 -- así el frontend
# no tiene que comprobar si una clave existe antes de leerla.
_STATUSES: tuple[TaskStatus, ...] = ("pending", "in_progress", "done")
_PRIORITIES: tuple[Priority, ...] = ("low", "medium", "high")


def _task_stats(db: Session, user: User) -> TaskStats:
    today = date.today()

    by_status = {status: 0 for status in _STATUSES}
    for status, count in (
        db.query(Task.status, func.count(Task.id)).filter(Task.user_id == user.id).group_by(Task.status).all()
    ):
        by_status[status] = count

    by_priority = {priority: 0 for priority in _PRIORITIES}
    for priority, count in (
        db.query(Task.priority, func.count(Task.id)).filter(Task.user_id == user.id).group_by(Task.priority).all()
    ):
        by_priority[priority] = count

    total = db.query(func.count(Task.id)).filter(Task.user_id == user.id).scalar()
    # Igual que rag.py: una tarea "done" vencida ya no es relevante de cara a planificar.
    overdue = (
        db.query(func.count(Task.id))
        .filter(Task.user_id == user.id, Task.status != "done", Task.due_date < today)
        .scalar()
    )

    return TaskStats(total=total, by_status=by_status, by_priority=by_priority, overdue=overdue)


def _event_stats(db: Session, user: User) -> EventStats:
    now = datetime.now(timezone.utc)
    in_7_days = now + timedelta(days=7)

    total = db.query(func.count(Event.id)).filter(Event.user_id == user.id).scalar()
    upcoming = db.query(func.count(Event.id)).filter(Event.user_id == user.id, Event.end_time >= now).scalar()
    next_7_days = (
        db.query(func.count(Event.id))
        .filter(Event.user_id == user.id, Event.start_time >= now, Event.start_time <= in_7_days)
        .scalar()
    )

    return EventStats(total=total, upcoming=upcoming, next_7_days=next_7_days)


def _goal_stats(db: Session, user: User) -> GoalStats:
    today = date.today()

    total = db.query(func.count(Goal.id)).filter(Goal.user_id == user.id).scalar()
    overdue = db.query(func.count(Goal.id)).filter(Goal.user_id == user.id, Goal.target_date < today).scalar()
    # Task.user_id ya basta para acotar al usuario -- el goal_id de una Task siempre
    # apunta a un Goal del mismo usuario (validado al crear/editar, ver task_tools.py).
    with_tasks = (
        db.query(func.count(func.distinct(Task.goal_id)))
        .filter(Task.user_id == user.id, Task.goal_id.isnot(None))
        .scalar()
    )

    return GoalStats(total=total, overdue=overdue, with_tasks=with_tasks)


def get_stats_for_user(db: Session, user: User) -> StatsOut:
    return StatsOut(
        tasks=_task_stats(db, user),
        events=_event_stats(db, user),
        goals=_goal_stats(db, user),
    )
