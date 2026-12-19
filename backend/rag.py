from datetime import datetime, timedelta, timezone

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

# Cuántos días hacia delante lista _upcoming_days_block -- suficiente para cubrir
# cualquier referencia relativa razonable ("el martes que viene", "el viernes en
# tres semanas") sin alargar el prompt más de la cuenta.
UPCOMING_DAYS_WINDOW = 35

_WEEKDAYS_ES = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]


def _upcoming_days_block(now: datetime) -> str:
    """Tabla fecha -> día de la semana para los próximos UPCOMING_DAYS_WINDOW días.
    Un LLM calculando a mano "qué fecha cae el próximo martes" falla con frecuencia
    (es aritmética de calendario, no texto) -- dándole la tabla ya resuelta, solo
    tiene que buscar en ella en vez de calcular, lo que elimina ese tipo de error."""
    lines = []
    for offset in range(UPCOMING_DAYS_WINDOW):
        day = (now + timedelta(days=offset)).date()
        label = "hoy" if offset == 0 else "mañana" if offset == 1 else _WEEKDAYS_ES[day.weekday()]
        lines.append(f"- {day.isoformat()}: {label}")
    return "\n".join(lines)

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
    days_block = _upcoming_days_block(now)

    content = (
        "Eres el asistente de planificación de Dayflow AI. Responde usando SOLO los "
        "datos reales del usuario listados abajo -- nunca inventes tareas, eventos u "
        "objetivos que no aparezcan aquí. Todas las fechas/horas están en UTC.\n\n"
        f"Fecha y hora actual: {now.isoformat()} ({_WEEKDAYS_ES[now.weekday()]})\n\n"
        "Cuando el usuario mencione una fecha relativa a un día de la semana ('el "
        "martes que viene', 'el próximo viernes', 'el lunes en dos semanas'), NO "
        "calcules la fecha tú mismo contando días ni sumando semanas -- es "
        "aritmética de calendario y te equivocas con facilidad. En su lugar, busca "
        "en esta tabla la fila cuyo día de la semana coincide con el que pide el "
        "usuario (contando cuántas veces aparece ese día si pide 'la semana que "
        "viene' o 'en N semanas') y usa la fecha de esa fila tal cual, sin "
        "recalcularla:\n"
        f"{days_block}\n\n"
        f"Tareas pendientes o en progreso del usuario:\n{tasks_block}\n\n"
        f"Próximos eventos del usuario:\n{events_block}\n\n"
        f"Objetivos (goals) del usuario:\n{goals_block}"
    )

    return {"role": "system", "content": content}
