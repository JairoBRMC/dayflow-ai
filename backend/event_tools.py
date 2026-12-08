"""Lógica de negocio de Event, compartida entre los endpoints HTTP (main.py) y las
tool-calls de function calling (function_calling.py) -- mismo patrón que
task_tools.py."""

import uuid

from sqlalchemy.orm import Session

from models import Event, User
from schemas import EventCreate, EventUpdate


class EventNotFoundError(Exception):
    """El evento no existe, o no es del usuario -- mismo 404 "ciego" que el resto de
    la API (ver _get_owned_or_404 en main.py): no se distingue un caso del otro."""


class InvalidTimeRangeError(Exception):
    """end_time no quedó posterior a start_time tras aplicar la actualización."""


def create_event_for_user(db: Session, user: User, data: EventCreate) -> Event:
    new_event = Event(**data.model_dump(), user_id=user.id)
    db.add(new_event)
    db.commit()
    db.refresh(new_event)
    return new_event


def list_events_for_user(db: Session, user: User) -> list[Event]:
    return db.query(Event).filter(Event.user_id == user.id).order_by(Event.start_time).all()


def update_event_for_user(db: Session, user: User, event_id: uuid.UUID, data: EventUpdate) -> Event:
    event = db.query(Event).filter(Event.id == event_id, Event.user_id == user.id).first()
    if event is None:
        raise EventNotFoundError()
    updates = data.model_dump(exclude_unset=True)
    # Se valida el rango resultante ANTES de tocar el objeto ORM (no con setattr +
    # comprobar después): si se mutara primero, un rango inválido dejaría el
    # objeto "sucio" en la sesión -- en el flujo normal de un endpoint HTTP eso no
    # se nota porque la petición termina ahí y la sesión se descarta sin commit,
    # pero en el chat la misma sesión sigue viva para las siguientes rondas de
    # tool calls y se commitea igualmente al guardar el ChatMessage final,
    # persistiendo el cambio inválido que debería haberse rechazado.
    new_start = updates.get("start_time", event.start_time)
    new_end = updates.get("end_time", event.end_time)
    if new_end <= new_start:
        raise InvalidTimeRangeError()
    for field, value in updates.items():
        setattr(event, field, value)
    db.commit()
    db.refresh(event)
    return event


def delete_event_for_user(db: Session, user: User, event_id: uuid.UUID) -> None:
    event = db.query(Event).filter(Event.id == event_id, Event.user_id == user.id).first()
    if event is None:
        raise EventNotFoundError()
    db.delete(event)
    db.commit()
