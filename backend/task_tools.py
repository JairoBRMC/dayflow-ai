"""Lógica de negocio de Task, compartida entre los endpoints HTTP (main.py) y las
tool-calls de function calling (function_calling.py) -- un único sitio reusado por
los dos en vez de reimplementar las mismas queries por separado."""

import uuid

from sqlalchemy.orm import Session

from goal_tools import get_goal_for_user
from models import Task, User
from schemas import Priority, TaskCreate, TaskStatus, TaskUpdate


class TaskNotFoundError(Exception):
    """La tarea no existe, o no es del usuario -- mismo 404 "ciego" que el resto de
    la API (ver _get_owned_or_404 en main.py): no se distingue un caso del otro."""


def create_task_for_user(db: Session, user: User, data: TaskCreate) -> Task:
    if data.goal_id is not None:
        # Lanza GoalNotFoundError si el goal no existe o no es del usuario --
        # igual que el resto de referencias por id en esta API, antes de tocar
        # nada (ver la nota de event_tools.py sobre validar antes de mutar).
        get_goal_for_user(db, user, data.goal_id)
    new_task = Task(**data.model_dump(), user_id=user.id)
    db.add(new_task)
    db.commit()
    db.refresh(new_task)
    return new_task


def list_tasks_for_user(
    db: Session,
    user: User,
    status: TaskStatus | None = None,
    priority: Priority | None = None,
) -> list[Task]:
    query = db.query(Task).filter(Task.user_id == user.id)
    if status is not None:
        query = query.filter(Task.status == status)
    if priority is not None:
        query = query.filter(Task.priority == priority)
    return query.order_by(Task.created_at.desc()).all()


def update_task_for_user(db: Session, user: User, task_id: uuid.UUID, data: TaskUpdate) -> Task:
    task = db.query(Task).filter(Task.id == task_id, Task.user_id == user.id).first()
    if task is None:
        raise TaskNotFoundError()
    updates = data.model_dump(exclude_unset=True)
    if updates.get("goal_id") is not None:
        get_goal_for_user(db, user, updates["goal_id"])
    for field, value in updates.items():
        setattr(task, field, value)
    db.commit()
    db.refresh(task)
    return task


def delete_task_for_user(db: Session, user: User, task_id: uuid.UUID) -> None:
    task = db.query(Task).filter(Task.id == task_id, Task.user_id == user.id).first()
    if task is None:
        raise TaskNotFoundError()
    db.delete(task)
    db.commit()
