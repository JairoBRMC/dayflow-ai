import os
import uuid
from typing import Optional, Type, TypeVar

from fastapi import Depends, FastAPI, HTTPException, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordRequestForm
from groq import APIError as GroqAPIError
from sqlalchemy.orm import Session

from auth import (
    create_access_token,
    create_refresh_token,
    decode_token,
    get_current_user,
    hash_password,
    verify_password,
)
from database import Base, get_db
from event_tools import (
    EventNotFoundError,
    InvalidTimeRangeError,
    create_event_for_user,
    delete_event_for_user,
    list_events_for_user,
    update_event_for_user,
)
from function_calling import TOOLS, execute_tool_call
from goal_tools import (
    GoalNotFoundError,
    create_goal_for_user,
    delete_goal_for_user,
    list_goals_for_user,
    update_goal_for_user,
)
from groq_client import get_chat_completion
from models import ChatMessage, Conversation, Event, Goal, Task, User
from rag import build_context_message
from schemas import (
    ChatRequest,
    ConversationCreate,
    ConversationDetail,
    ConversationOut,
    EventCreate,
    EventOut,
    EventUpdate,
    GoalCreate,
    GoalOut,
    GoalUpdate,
    MessageOut,
    Priority,
    RefreshRequest,
    StatsOut,
    TaskCreate,
    TaskOut,
    TaskStatus,
    TaskUpdate,
    Token,
    UserCreate,
    UserOut,
)
from stats_tools import get_stats_for_user
from task_tools import (
    TaskNotFoundError,
    create_task_for_user,
    delete_task_for_user,
    list_tasks_for_user,
    update_task_for_user,
)

app = FastAPI(title="Dayflow AI")

# Sin esto el navegador bloquea toda petición del frontend (Vite, otro origen) aunque
# la API responda bien -- CORS es una restricción del navegador, no se nota con curl
# ni con axios/node. Lista separada por comas, configurable porque el puerto de Vite
# puede no ser el 5173 por defecto si ese puerto ya está ocupado.
cors_origins = os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

ModelType = TypeVar("ModelType", bound=Base)


def _get_owned_or_404(model: Type[ModelType], obj_id: uuid.UUID, owner_id: uuid.UUID, db: Session) -> ModelType:
    """Busca un registro por id perteneciente a owner_id. 404 si no existe O si es de otro
    usuario -- así nadie puede distinguir "no existe" de "existe pero no es tuyo"."""
    obj = db.query(model).filter(model.id == obj_id, model.user_id == owner_id).first()
    if obj is None:
        raise HTTPException(status_code=404, detail=f"{model.__name__} not found")
    return obj


@app.get("/health")
def health_check():
    return {"status": "ok"}


@app.post("/auth/register", response_model=UserOut, status_code=201)
def register(user: UserCreate, db: Session = Depends(get_db)):
    if db.query(User).filter(User.email == user.email).first() is not None:
        raise HTTPException(status_code=400, detail="Email already registered")
    new_user = User(email=user.email, hashed_password=hash_password(user.password))
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return new_user


@app.post("/auth/login", response_model=Token)
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == form_data.username).first()
    if user is None or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=401,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return Token(
        access_token=create_access_token(user.id),
        refresh_token=create_refresh_token(user.id),
    )


@app.post("/auth/refresh", response_model=Token)
def refresh(payload: RefreshRequest, db: Session = Depends(get_db)):
    user_id = decode_token(payload.refresh_token, expected_type="refresh")
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=401, detail="No se pudo validar las credenciales")
    return Token(
        access_token=create_access_token(user.id),
        refresh_token=create_refresh_token(user.id),
    )


@app.get("/auth/me", response_model=UserOut)
def get_me(current_user: User = Depends(get_current_user)):
    return current_user


@app.post("/tasks", response_model=TaskOut)
def create_task(task: TaskCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    try:
        return create_task_for_user(db, current_user, task)
    except GoalNotFoundError:
        raise HTTPException(status_code=404, detail="Goal not found")


@app.get("/tasks", response_model=list[TaskOut])
def list_tasks(
    status: Optional[TaskStatus] = None,
    priority: Optional[Priority] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return list_tasks_for_user(db, current_user, status, priority)


@app.get("/tasks/{task_id}", response_model=TaskOut)
def get_task(task_id: uuid.UUID, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return _get_owned_or_404(Task, task_id, current_user.id, db)


@app.put("/tasks/{task_id}", response_model=TaskOut)
def update_task(
    task_id: uuid.UUID,
    task_update: TaskUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # create_task/list_tasks/update_task_for_user son las mismas funciones que
    # ejecuta de verdad la tool-call "update_task" del chat (ver function_calling.py)
    # -- TaskNotFoundError es la versión "sin HTTP" de _get_owned_or_404, para que
    # esa lógica también la pueda usar el chat sin depender de FastAPI.
    try:
        return update_task_for_user(db, current_user, task_id, task_update)
    except TaskNotFoundError:
        raise HTTPException(status_code=404, detail="Task not found")
    except GoalNotFoundError:
        raise HTTPException(status_code=404, detail="Goal not found")


@app.delete("/tasks/{task_id}", status_code=204)
def delete_task(task_id: uuid.UUID, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    try:
        delete_task_for_user(db, current_user, task_id)
    except TaskNotFoundError:
        raise HTTPException(status_code=404, detail="Task not found")
    return Response(status_code=204)


@app.post("/events", response_model=EventOut)
def create_event(event: EventCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return create_event_for_user(db, current_user, event)


@app.get("/events", response_model=list[EventOut])
def list_events(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return list_events_for_user(db, current_user)


@app.get("/events/{event_id}", response_model=EventOut)
def get_event(event_id: uuid.UUID, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return _get_owned_or_404(Event, event_id, current_user.id, db)


@app.put("/events/{event_id}", response_model=EventOut)
def update_event(
    event_id: uuid.UUID,
    event_update: EventUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        return update_event_for_user(db, current_user, event_id, event_update)
    except EventNotFoundError:
        raise HTTPException(status_code=404, detail="Event not found")
    except InvalidTimeRangeError:
        raise HTTPException(status_code=422, detail="end_time debe ser posterior a start_time")


@app.delete("/events/{event_id}", status_code=204)
def delete_event(
    event_id: uuid.UUID, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)
):
    try:
        delete_event_for_user(db, current_user, event_id)
    except EventNotFoundError:
        raise HTTPException(status_code=404, detail="Event not found")
    return Response(status_code=204)


@app.post("/goals", response_model=GoalOut)
def create_goal(goal: GoalCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return create_goal_for_user(db, current_user, goal)


@app.get("/goals", response_model=list[GoalOut])
def list_goals(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return list_goals_for_user(db, current_user)


@app.get("/goals/{goal_id}", response_model=GoalOut)
def get_goal(goal_id: uuid.UUID, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return _get_owned_or_404(Goal, goal_id, current_user.id, db)


@app.put("/goals/{goal_id}", response_model=GoalOut)
def update_goal(
    goal_id: uuid.UUID,
    goal_update: GoalUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        return update_goal_for_user(db, current_user, goal_id, goal_update)
    except GoalNotFoundError:
        raise HTTPException(status_code=404, detail="Goal not found")


@app.delete("/goals/{goal_id}", status_code=204)
def delete_goal(goal_id: uuid.UUID, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    try:
        delete_goal_for_user(db, current_user, goal_id)
    except GoalNotFoundError:
        raise HTTPException(status_code=404, detail="Goal not found")
    return Response(status_code=204)


@app.get("/stats", response_model=StatsOut)
def get_stats(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return get_stats_for_user(db, current_user)


@app.post("/conversations", response_model=ConversationOut)
def create_conversation(
    payload: ConversationCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    conversation = Conversation(title=payload.title, user_id=current_user.id)
    db.add(conversation)
    db.commit()
    db.refresh(conversation)
    return conversation


@app.get("/conversations", response_model=list[ConversationOut])
def list_conversations(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return (
        db.query(Conversation)
        .filter(Conversation.user_id == current_user.id)
        .order_by(Conversation.created_at.desc())
        .all()
    )


@app.get("/conversations/{conversation_id}", response_model=ConversationDetail)
def get_conversation(
    conversation_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    conversation = _get_owned_or_404(Conversation, conversation_id, current_user.id, db)
    messages = (
        db.query(ChatMessage)
        .filter(ChatMessage.conversation_id == conversation.id)
        .order_by(ChatMessage.created_at)
        .all()
    )
    return ConversationDetail(
        id=conversation.id,
        title=conversation.title,
        created_at=conversation.created_at,
        messages=[MessageOut.model_validate(message) for message in messages],
    )


@app.delete("/conversations/{conversation_id}", status_code=204)
def delete_conversation(
    conversation_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    conversation = _get_owned_or_404(Conversation, conversation_id, current_user.id, db)
    db.delete(conversation)
    db.commit()
    return Response(status_code=204)


# Tope de idas y vueltas con Groq dentro de un mismo POST /chat cuando pide
# function calls encadenadas (p. ej. list_tasks y luego create_task). Es una red
# de seguridad, no un límite esperado en uso normal -- si un modelo se queda
# pidiendo funciones sin parar, esto evita que la petición se quede colgada.
MAX_TOOL_ROUNDS = 4


def _run_chat_with_tools(groq_messages: list[dict], db: Session, current_user: User) -> str:
    """Llama a Groq con las TOOLS disponibles. Si responde pidiendo una o más
    function calls, las ejecuta de verdad contra la DB (execute_tool_call, que
    reusa task_tools.py -- la misma lógica que /tasks) y vuelve a preguntarle con
    el resultado, hasta que conteste en lenguaje natural sin pedir más funciones."""
    conversation = list(groq_messages)

    for _ in range(MAX_TOOL_ROUNDS):
        message = get_chat_completion(conversation, tools=TOOLS)

        if not message.tool_calls:
            return message.content or ""

        conversation.append(
            {
                "role": "assistant",
                "content": message.content,
                "tool_calls": [tool_call.model_dump() for tool_call in message.tool_calls],
            }
        )
        for tool_call in message.tool_calls:
            result = execute_tool_call(tool_call.function.name, tool_call.function.arguments, db, current_user)
            conversation.append({"role": "tool", "tool_call_id": tool_call.id, "content": result})

    return message.content or "No he podido completar la petición, inténtalo de nuevo."


@app.post("/conversations/{conversation_id}/chat", response_model=MessageOut)
def chat(
    conversation_id: uuid.UUID,
    payload: ChatRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    conversation = _get_owned_or_404(Conversation, conversation_id, current_user.id, db)

    user_message = ChatMessage(conversation_id=conversation.id, role="user", content=payload.message)
    db.add(user_message)
    db.commit()

    # Todo el historial, incluido el mensaje que se acaba de guardar, para que Groq
    # "recuerde" la conversación -- sin esto cada mensaje se contestaría aislado.
    history = (
        db.query(ChatMessage)
        .filter(ChatMessage.conversation_id == conversation.id)
        .order_by(ChatMessage.created_at)
        .all()
    )
    # RAG básico: un mensaje de sistema con las tareas/eventos reales del usuario va
    # siempre primero, recalculado en cada llamada -- nunca se guarda como
    # ChatMessage, es contexto para Groq, no parte de la conversación visible.
    groq_messages = [build_context_message(db, current_user.id)] + [
        {"role": message.role, "content": message.content} for message in history
    ]

    try:
        reply_content = _run_chat_with_tools(groq_messages, db, current_user)
    except GroqAPIError as exc:
        raise HTTPException(status_code=502, detail="No se pudo obtener respuesta de Groq") from exc

    assistant_message = ChatMessage(conversation_id=conversation.id, role="assistant", content=reply_content)
    db.add(assistant_message)
    db.commit()
    db.refresh(assistant_message)
    return assistant_message
