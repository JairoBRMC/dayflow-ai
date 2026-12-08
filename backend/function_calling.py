"""Function calling para el chat: qué funciones puede pedir Groq (TOOLS) y cómo se
ejecutan de verdad contra la DB (execute_tool_call), reusando la misma lógica que
los endpoints HTTP de /tasks (ver task_tools.py)."""

import json
import uuid

from pydantic import ValidationError
from sqlalchemy.orm import Session

from models import User
from schemas import TaskCreate, TaskOut, TaskUpdate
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

        return json.dumps({"error": f"Función desconocida: {name}"})
    except TaskNotFoundError:
        return json.dumps({"error": "No existe ninguna tarea con ese id para este usuario."})
    except ValidationError as exc:
        # pydantic.ValidationError hereda de ValueError -- tiene que comprobarse
        # antes que el except ValueError genérico de abajo, o nunca se alcanzaría.
        return json.dumps({"error": f"Argumentos inválidos: {exc}"})
    except ValueError:
        # uuid.UUID(...) con un string que no es un UUID válido cae aquí.
        return json.dumps({"error": "task_id no es un UUID válido."})
