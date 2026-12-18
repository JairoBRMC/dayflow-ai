"""Lógica de negocio de Goal, compartida entre los endpoints HTTP (main.py), las
tool-calls de function calling (function_calling.py), y la validación del
goal_id opcional de Task (task_tools.py) -- mismo patrón que task_tools.py/
event_tools.py."""

import uuid

from sqlalchemy.orm import Session

from models import Goal, User
from schemas import GoalCreate, GoalUpdate


class GoalNotFoundError(Exception):
    """El goal no existe, o no es del usuario -- mismo 404 "ciego" que el resto de
    la API (ver _get_owned_or_404 en main.py): no se distingue un caso del otro.
    También se usa cuando un Task referencia un goal_id que no es válido para el
    usuario, por la misma razón."""


def get_goal_for_user(db: Session, user: User, goal_id: uuid.UUID) -> Goal:
    goal = db.query(Goal).filter(Goal.id == goal_id, Goal.user_id == user.id).first()
    if goal is None:
        raise GoalNotFoundError()
    return goal


def create_goal_for_user(db: Session, user: User, data: GoalCreate) -> Goal:
    new_goal = Goal(**data.model_dump(), user_id=user.id)
    db.add(new_goal)
    db.commit()
    db.refresh(new_goal)
    return new_goal


def list_goals_for_user(db: Session, user: User) -> list[Goal]:
    return db.query(Goal).filter(Goal.user_id == user.id).order_by(Goal.created_at.desc()).all()


def update_goal_for_user(db: Session, user: User, goal_id: uuid.UUID, data: GoalUpdate) -> Goal:
    goal = get_goal_for_user(db, user, goal_id)
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(goal, field, value)
    db.commit()
    db.refresh(goal)
    return goal


def delete_goal_for_user(db: Session, user: User, goal_id: uuid.UUID) -> None:
    goal = get_goal_for_user(db, user, goal_id)
    db.delete(goal)
    db.commit()
