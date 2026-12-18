"""Function calling para el chat: qué funciones puede pedir Groq (TOOLS) y cómo se
ejecutan de verdad contra la DB (execute_tool_call), reusando la misma lógica que
los endpoints HTTP de /tasks, /events y /goals (ver task_tools.py/event_tools.py/
goal_tools.py)."""

import json
import uuid

from pydantic import ValidationError
from sqlalchemy.orm import Session

from event_tools import (
    EventNotFoundError,
    InvalidTimeRangeError,
    create_event_for_user,
    delete_event_for_user,
    list_events_for_user,
    update_event_for_user,
)
from goal_tools import (
    GoalNotFoundError,
    create_goal_for_user,
    delete_goal_for_user,
    list_goals_for_user,
    update_goal_for_user,
)
from models import User
from schemas import (
    EventCreate,
    EventOut,
    EventUpdate,
    GoalCreate,
    GoalOut,
    GoalUpdate,
    TaskCreate,
    TaskOut,
    TaskUpdate,
)
from task_tools import (
    TaskNotFoundError,
    create_task_for_user,
    delete_task_for_user,
    list_tasks_for_user,
    update_task_for_user,
)

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "create_task",
            "description": "Crea una nueva tarea para el usuario autenticado.",
            "parameters": {
                "type": "object",
                "properties": {
                    "title": {"type": "string", "description": "Título de la tarea."},
                    "description": {
                        "type": "string",
                        "description": "Detalle adicional de la tarea, opcional.",
                    },
                    "priority": {
                        "type": "string",
                        "enum": ["low", "medium", "high"],
                        "description": "Prioridad de la tarea. Si no se indica, queda en 'medium'.",
                    },
                    "due_date": {
                        "type": "string",
                        "description": "Fecha límite en formato YYYY-MM-DD, opcional.",
                    },
                    "goal_id": {
                        "type": "string",
                        "description": (
                            "UUID de un goal (objetivo) del usuario al que agrupar esta "
                            "tarea, opcional. Para saberlo normalmente hace falta llamar "
                            "antes a list_goals."
                        ),
                    },
                },
                "required": ["title"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "update_task",
            "description": (
                "Actualiza una tarea existente del usuario autenticado. Es una "
                "actualización parcial: solo cambian los campos que se indiquen, "
                "el resto queda como estaba. Para saber el task_id de una tarea "
                "normalmente hace falta llamar antes a list_tasks."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "task_id": {
                        "type": "string",
                        "description": "UUID de la tarea a actualizar.",
                    },
                    "title": {"type": "string"},
                    "description": {"type": "string"},
                    "status": {
                        "type": "string",
                        "enum": ["pending", "in_progress", "done"],
                        "description": "Nuevo estado de la tarea.",
                    },
                    "priority": {"type": "string", "enum": ["low", "medium", "high"]},
                    "due_date": {"type": "string", "description": "YYYY-MM-DD"},
                    "goal_id": {
                        "type": "string",
                        "description": "UUID de un goal al que agrupar esta tarea, opcional.",
                    },
                },
                "required": ["task_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_tasks",
            "description": (
                "Lista las tareas del usuario autenticado, opcionalmente filtradas "
                "por status y/o priority. Úsala para saber qué tareas existen y sus "
                "ids antes de editar o borrar una."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "status": {"type": "string", "enum": ["pending", "in_progress", "done"]},
                    "priority": {"type": "string", "enum": ["low", "medium", "high"]},
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "delete_task",
            "description": (
                "Borra permanentemente una tarea del usuario autenticado. Para saber "
                "el task_id de una tarea normalmente hace falta llamar antes a "
                "list_tasks."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "task_id": {
                        "type": "string",
                        "description": "UUID de la tarea a borrar.",
                    },
                },
                "required": ["task_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "create_event",
            "description": "Crea un nuevo evento en el calendario del usuario autenticado.",
            "parameters": {
                "type": "object",
                "properties": {
                    "title": {"type": "string", "description": "Título del evento."},
                    "description": {
                        "type": "string",
                        "description": "Detalle adicional del evento, opcional.",
                    },
                    "start_time": {
                        "type": "string",
                        "description": "Inicio del evento, en formato ISO 8601 (ej. 2026-12-10T09:00:00Z). Usa UTC.",
                    },
                    "end_time": {
                        "type": "string",
                        "description": (
                            "Fin del evento, en formato ISO 8601. Tiene que ser posterior a "
                            "start_time. Usa UTC."
                        ),
                    },
                },
                "required": ["title", "start_time", "end_time"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "update_event",
            "description": (
                "Actualiza un evento existente del usuario autenticado. Es una "
                "actualización parcial: solo cambian los campos que se indiquen, "
                "el resto queda como estaba. Para saber el event_id de un evento "
                "normalmente hace falta llamar antes a list_events."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "event_id": {
                        "type": "string",
                        "description": "UUID del evento a actualizar.",
                    },
                    "title": {"type": "string"},
                    "description": {"type": "string"},
                    "start_time": {"type": "string", "description": "ISO 8601, UTC."},
                    "end_time": {"type": "string", "description": "ISO 8601, UTC."},
                },
                "required": ["event_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_events",
            "description": (
                "Lista los eventos del calendario del usuario autenticado, ordenados "
                "por start_time. Úsala para saber qué eventos existen y sus ids antes "
                "de editar o borrar uno."
            ),
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "delete_event",
            "description": (
                "Borra permanentemente un evento del usuario autenticado. Para saber "
                "el event_id de un evento normalmente hace falta llamar antes a "
                "list_events."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "event_id": {
                        "type": "string",
                        "description": "UUID del evento a borrar.",
                    },
                },
                "required": ["event_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "create_goal",
            "description": (
                "Crea un nuevo objetivo (goal) para el usuario autenticado, para "
                "agrupar tareas relacionadas bajo un propósito común."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "title": {"type": "string", "description": "Título del objetivo."},
                    "description": {
                        "type": "string",
                        "description": "Detalle adicional del objetivo, opcional.",
                    },
                    "target_date": {
                        "type": "string",
                        "description": "Fecha objetivo en formato YYYY-MM-DD, opcional.",
                    },
                },
                "required": ["title"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "update_goal",
            "description": (
                "Actualiza un objetivo existente del usuario autenticado. Es una "
                "actualización parcial: solo cambian los campos que se indiquen, "
                "el resto queda como estaba. Para saber el goal_id de un objetivo "
                "normalmente hace falta llamar antes a list_goals."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "goal_id": {
                        "type": "string",
                        "description": "UUID del objetivo a actualizar.",
                    },
                    "title": {"type": "string"},
                    "description": {"type": "string"},
                    "target_date": {"type": "string", "description": "YYYY-MM-DD"},
                },
                "required": ["goal_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_goals",
            "description": (
                "Lista los objetivos (goals) del usuario autenticado. Úsala para "
                "saber qué objetivos existen y sus ids antes de editarlos, borrarlos, "
                "o agrupar una tarea bajo uno de ellos."
            ),
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "delete_goal",
            "description": (
                "Borra permanentemente un objetivo del usuario autenticado. No borra "
                "las tareas que tuviera agrupadas, solo quedan sin objetivo asociado. "
                "Para saber el goal_id de un objetivo normalmente hace falta llamar "
                "antes a list_goals."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "goal_id": {
                        "type": "string",
                        "description": "UUID del objetivo a borrar.",
                    },
                },
                "required": ["goal_id"],
            },
        },
    },
]


def execute_tool_call(name: str, raw_arguments: str, db: Session, user: User) -> str:
    """Ejecuta de verdad una tool-call contra la DB y devuelve un string JSON.
    Ese string es el contenido del mensaje role="tool" que vuelve a Groq -- no hay
    una petición HTTP en curso en ese punto, así que los errores se devuelven como
    JSON (para que Groq se lo explique al usuario) en vez de levantar una
    excepción."""
    try:
        arguments = json.loads(raw_arguments) if raw_arguments else {}
    except json.JSONDecodeError:
        return json.dumps({"error": "Argumentos inválidos: no es JSON válido."})

    try:
        if name == "create_task":
            task = create_task_for_user(db, user, TaskCreate(**arguments))
            return TaskOut.model_validate(task).model_dump_json()

        if name == "update_task":
            task_id = arguments.pop("task_id", None)
            if task_id is None:
                return json.dumps({"error": "Falta el campo task_id."})
            task = update_task_for_user(db, user, uuid.UUID(task_id), TaskUpdate(**arguments))
            return TaskOut.model_validate(task).model_dump_json()

        if name == "list_tasks":
            tasks = list_tasks_for_user(
                db, user, status=arguments.get("status"), priority=arguments.get("priority")
            )
            return json.dumps([TaskOut.model_validate(task).model_dump(mode="json") for task in tasks])

        if name == "delete_task":
            task_id = arguments.get("task_id")
            if task_id is None:
                return json.dumps({"error": "Falta el campo task_id."})
            delete_task_for_user(db, user, uuid.UUID(task_id))
            return json.dumps({"deleted": True, "task_id": task_id})

        if name == "create_event":
            event = create_event_for_user(db, user, EventCreate(**arguments))
            return EventOut.model_validate(event).model_dump_json()

        if name == "update_event":
            event_id = arguments.pop("event_id", None)
            if event_id is None:
                return json.dumps({"error": "Falta el campo event_id."})
            event = update_event_for_user(db, user, uuid.UUID(event_id), EventUpdate(**arguments))
            return EventOut.model_validate(event).model_dump_json()

        if name == "list_events":
            events = list_events_for_user(db, user)
            return json.dumps([EventOut.model_validate(event).model_dump(mode="json") for event in events])

        if name == "delete_event":
            event_id = arguments.get("event_id")
            if event_id is None:
                return json.dumps({"error": "Falta el campo event_id."})
            delete_event_for_user(db, user, uuid.UUID(event_id))
            return json.dumps({"deleted": True, "event_id": event_id})

        if name == "create_goal":
            goal = create_goal_for_user(db, user, GoalCreate(**arguments))
            return GoalOut.model_validate(goal).model_dump_json()

        if name == "update_goal":
            goal_id = arguments.pop("goal_id", None)
            if goal_id is None:
                return json.dumps({"error": "Falta el campo goal_id."})
            goal = update_goal_for_user(db, user, uuid.UUID(goal_id), GoalUpdate(**arguments))
            return GoalOut.model_validate(goal).model_dump_json()

        if name == "list_goals":
            goals = list_goals_for_user(db, user)
            return json.dumps([GoalOut.model_validate(goal).model_dump(mode="json") for goal in goals])

        if name == "delete_goal":
            goal_id = arguments.get("goal_id")
            if goal_id is None:
                return json.dumps({"error": "Falta el campo goal_id."})
            delete_goal_for_user(db, user, uuid.UUID(goal_id))
            return json.dumps({"deleted": True, "goal_id": goal_id})

        return json.dumps({"error": f"Función desconocida: {name}"})
    except TaskNotFoundError:
        return json.dumps({"error": "No existe ninguna tarea con ese id para este usuario."})
    except EventNotFoundError:
        return json.dumps({"error": "No existe ningún evento con ese id para este usuario."})
    except GoalNotFoundError:
        return json.dumps({"error": "No existe ningún objetivo con ese id para este usuario."})
    except InvalidTimeRangeError:
        return json.dumps({"error": "end_time debe ser posterior a start_time."})
    except ValidationError as exc:
        # pydantic.ValidationError hereda de ValueError -- tiene que comprobarse
        # antes que el except ValueError genérico de abajo, o nunca se alcanzaría.
        return json.dumps({"error": f"Argumentos inválidos: {exc}"})
    except ValueError:
        # uuid.UUID(...) con un string que no es un UUID válido cae aquí.
        return json.dumps({"error": "El id indicado no es un UUID válido."})
