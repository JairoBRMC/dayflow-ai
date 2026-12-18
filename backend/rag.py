from datetime import datetime, timezone

from sqlalchemy import case
from sqlalchemy.orm import Session

from models import Event, Goal, Task

# RAG básico: sin embeddings ni búsqueda semántica -- con lo poco que acumula un
# usuario (tareas/eventos de uso personal), inyectar todo lo relevante directamente
# en el prompt es más simple y suficiente que montar un pipeline de recuperación.
# Estos límites son solo una red de seguridad para que el prompt no crezca sin fin
# a medida que el usuario acumula históricos.
MAX_TASKS = 30
MAX_EVENTS = 30
MAX_GOALS = 30

# Orden de prioridad para el ORDER BY -- comparar "high"/"medium"/"low" como texto
# los pondría en orden alfabético (high, low, medium), no por urgencia real.
_PRIORITY_RANK = case(
    (Task.priority == "high", 0),
    (Task.priority == "medium", 1),
    (Task.priority == "low", 2),
    else_=3,
)


def _format_task(task: Task) -> str:
    due = task.due_date.isoformat() if task.due_date else "sin fecha límite"
    return f"- [{task.status}] {task.title} (prioridad: {task.priority}, vence: {due})"


def _format_event(event: Event) -> str:
    return f"- {event.start_time.isoformat()} a {event.end_time.isoformat()}: {event.title}"


def _format_goal(goal: Goal) -> str:
    target = goal.target_date.isoformat() if goal.target_date else "sin fecha objetivo"
    return f"- {goal.title} (fecha objetivo: {target})"


def build_context_message(db: Session, user_id) -> dict:
    """Mensaje de sistema con las tareas/eventos reales del usuario, para que Groq
    planifique con datos reales en vez de inventarlos. Se reconstruye en cada
    llamada (nunca se guarda como ChatMessage) para reflejar siempre el estado
    actual, y solo mira las filas del propio user_id -- mismo filtro que
    GET /tasks y GET /events."""
    pending_tasks = (
        db.query(Task)
        .filter(Task.user_id == user_id, Task.status != "done")
        .order_by(Task.due_date.is_(None), Task.due_date, _PRIORITY_RANK)
        .limit(MAX_TASKS)
        .all()
    )

    now = datetime.now(timezone.utc)
    upcoming_events = (
        db.query(Event)
        .filter(Event.user_id == user_id, Event.end_time >= now)
        .order_by(Event.start_time)
        .limit(MAX_EVENTS)
        .all()
    )

    goals = (
        db.query(Goal)
        .filter(Goal.user_id == user_id)
        .order_by(Goal.target_date.is_(None), Goal.target_date)
        .limit(MAX_GOALS)
        .all()
    )

    tasks_block = "\n".join(_format_task(task) for task in pending_tasks) or "(ninguna)"
    events_block = "\n".join(_format_event(event) for event in upcoming_events) or "(ninguno)"
    goals_block = "\n".join(_format_goal(goal) for goal in goals) or "(ninguno)"

    content = (
        "Eres el asistente de planificación de Dayflow AI. Responde usando SOLO los "
        "datos reales del usuario listados abajo -- nunca inventes tareas, eventos u "
        "objetivos que no aparezcan aquí. Todas las fechas/horas están en UTC.\n\n"
        f"Fecha y hora actual: {now.isoformat()}\n\n"
        f"Tareas pendientes o en progreso del usuario:\n{tasks_block}\n\n"
        f"Próximos eventos del usuario:\n{events_block}\n\n"
        f"Objetivos (goals) del usuario:\n{goals_block}"
    )

    return {"role": "system", "content": content}
