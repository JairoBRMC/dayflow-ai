import json
import types
import uuid

import httpx
import pytest
from fastapi.testclient import TestClient
from groq import APIError as GroqAPIError

import main

client = TestClient(main.app)


def _fake_tool_call(call_id: str, name: str, arguments: dict) -> types.SimpleNamespace:
    arguments_json = json.dumps(arguments)
    function = types.SimpleNamespace(name=name, arguments=arguments_json)
    tool_call = types.SimpleNamespace(id=call_id, type="function", function=function)
    tool_call.model_dump = lambda: {
        "id": call_id,
        "type": "function",
        "function": {"name": name, "arguments": arguments_json},
    }
    return tool_call


def _fake_message(content: str | None = None, tool_calls: list | None = None) -> types.SimpleNamespace:
    """El mensaje de respuesta real del SDK de Groq tiene .content y .tool_calls
    (y cada tool_call tiene .id/.type/.function.name/.function.arguments, más un
    .model_dump() -- ver groq_client.py). Este doble imita exactamente esa forma."""
    return types.SimpleNamespace(content=content, tool_calls=tool_calls)


@pytest.fixture
def fake_groq(monkeypatch):
    """Sustituye la llamada real a Groq por un doble determinista y sin red: los
    tests de este archivo no deben depender de la API externa ni gastar cuota.
    Por defecto responde con un solo mensaje de texto ("respuesta simulada") sin
    pedir ninguna tool call; los tests de function calling sustituyen
    `.responses` por su propia cola de mensajes para simular que Groq pide una
    función antes de responder en lenguaje natural."""
    state = types.SimpleNamespace(
        calls=[],
        tools_received=[],
        responses=[_fake_message(content="respuesta simulada")],
    )

    def _fake(messages, tools=None):
        state.calls.append(messages)
        state.tools_received.append(tools)
        if len(state.responses) > 1:
            return state.responses.pop(0)
        return state.responses[0]

    monkeypatch.setattr(main, "get_chat_completion", _fake)
    return state


@pytest.fixture
def created_conversation(auth_headers):
    response = client.post("/conversations", json={"title": "chat de test"}, headers=auth_headers)
    assert response.status_code == 200
    conversation = response.json()
    yield conversation, auth_headers
    client.delete(f"/conversations/{conversation['id']}", headers=auth_headers)


def test_chat_requires_auth(created_conversation):
    conversation, _headers = created_conversation
    response = client.post(f"/conversations/{conversation['id']}/chat", json={"message": "hola"})
    assert response.status_code == 401


def test_chat_not_found_returns_404(auth_headers, fake_groq):
    response = client.post(
        f"/conversations/{uuid.uuid4()}/chat", json={"message": "hola"}, headers=auth_headers
    )
    assert response.status_code == 404
    assert fake_groq.calls == []  # ni se debería haber llamado a Groq


def test_chat_rejects_empty_message(created_conversation, fake_groq):
    conversation, headers = created_conversation
    response = client.post(f"/conversations/{conversation['id']}/chat", json={"message": ""}, headers=headers)
    assert response.status_code == 422
    assert fake_groq.calls == []


def test_chat_saves_and_returns_assistant_reply(created_conversation, fake_groq):
    conversation, headers = created_conversation
    response = client.post(
        f"/conversations/{conversation['id']}/chat", json={"message": "hola"}, headers=headers
    )
    assert response.status_code == 200
    body = response.json()
    assert body["role"] == "assistant"
    assert body["content"] == "respuesta simulada"

    detail = client.get(f"/conversations/{conversation['id']}", headers=headers).json()
    assert [(m["role"], m["content"]) for m in detail["messages"]] == [
        ("user", "hola"),
        ("assistant", "respuesta simulada"),
    ]


def test_chat_sends_full_history_to_groq(created_conversation, fake_groq):
    conversation, headers = created_conversation
    client.post(f"/conversations/{conversation['id']}/chat", json={"message": "primero"}, headers=headers)
    client.post(f"/conversations/{conversation['id']}/chat", json={"message": "segundo"}, headers=headers)

    # en la segunda llamada, Groq debería recibir el mensaje de sistema (RAG) más
    # los 3 mensajes previos (user, assistant, user) para "recordar" la
    # conversación, no solo el último mensaje
    second_call_messages = fake_groq.calls[1]
    assert second_call_messages[0]["role"] == "system"
    assert [m["role"] for m in second_call_messages[1:]] == ["user", "assistant", "user"]
    assert [m["content"] for m in second_call_messages[1:]] == ["primero", "respuesta simulada", "segundo"]


def test_chat_passes_tool_definitions_to_groq(created_conversation, fake_groq):
    conversation, headers = created_conversation
    client.post(f"/conversations/{conversation['id']}/chat", json={"message": "hola"}, headers=headers)

    assert fake_groq.tools_received[0] == main.TOOLS
    assert {tool["function"]["name"] for tool in main.TOOLS} == {
        "create_task",
        "update_task",
        "list_tasks",
        "delete_task",
        "create_event",
        "update_event",
        "list_events",
        "delete_event",
        "create_goal",
        "update_goal",
        "list_goals",
        "delete_goal",
    }


def test_chat_system_message_includes_real_tasks_and_events(created_conversation, fake_groq):
    conversation, headers = created_conversation
    task = client.post(
        "/tasks", json={"title": "Comprar leche", "priority": "high"}, headers=headers
    ).json()
    event = client.post(
        "/events",
        json={
            "title": "Reunión de equipo",
            "start_time": "2099-01-01T10:00:00Z",
            "end_time": "2099-01-01T11:00:00Z",
        },
        headers=headers,
    ).json()
    goal = client.post("/goals", json={"title": "Aprender guitarra"}, headers=headers).json()

    client.post(f"/conversations/{conversation['id']}/chat", json={"message": "hola"}, headers=headers)

    system_content = fake_groq.calls[0][0]["content"]
    assert "Comprar leche" in system_content
    assert "Reunión de equipo" in system_content
    assert "Aprender guitarra" in system_content

    client.delete(f"/tasks/{task['id']}", headers=headers)
    client.delete(f"/events/{event['id']}", headers=headers)
    client.delete(f"/goals/{goal['id']}", headers=headers)


def test_chat_system_message_excludes_done_tasks(created_conversation, fake_groq):
    conversation, headers = created_conversation
    task = client.post("/tasks", json={"title": "Tarea ya terminada"}, headers=headers).json()
    client.put(f"/tasks/{task['id']}", json={"status": "done"}, headers=headers)

    client.post(f"/conversations/{conversation['id']}/chat", json={"message": "hola"}, headers=headers)

    system_content = fake_groq.calls[0][0]["content"]
    assert "Tarea ya terminada" not in system_content

    client.delete(f"/tasks/{task['id']}", headers=headers)


def test_chat_system_message_excludes_past_events(created_conversation, fake_groq):
    conversation, headers = created_conversation
    event = client.post(
        "/events",
        json={
            "title": "Evento que ya pasó",
            "start_time": "2020-01-01T10:00:00Z",
            "end_time": "2020-01-01T11:00:00Z",
        },
        headers=headers,
    ).json()

    client.post(f"/conversations/{conversation['id']}/chat", json={"message": "hola"}, headers=headers)

    system_content = fake_groq.calls[0][0]["content"]
    assert "Evento que ya pasó" not in system_content

    client.delete(f"/events/{event['id']}", headers=headers)


def test_chat_system_message_excludes_other_users_data(created_conversation, other_user_headers, fake_groq):
    conversation, headers = created_conversation
    other_task = client.post(
        "/tasks", json={"title": "Tarea de otro usuario"}, headers=other_user_headers
    ).json()
    other_goal = client.post(
        "/goals", json={"title": "Goal de otro usuario"}, headers=other_user_headers
    ).json()

    client.post(f"/conversations/{conversation['id']}/chat", json={"message": "hola"}, headers=headers)

    system_content = fake_groq.calls[0][0]["content"]
    assert "Tarea de otro usuario" not in system_content
    assert "Goal de otro usuario" not in system_content

    client.delete(f"/tasks/{other_task['id']}", headers=other_user_headers)
    client.delete(f"/goals/{other_goal['id']}", headers=other_user_headers)


def test_chat_cannot_use_another_users_conversation(created_conversation, other_user_headers, fake_groq):
    conversation, _owner_headers = created_conversation
    response = client.post(
        f"/conversations/{conversation['id']}/chat", json={"message": "hola"}, headers=other_user_headers
    )
    assert response.status_code == 404
    assert fake_groq.calls == []


def test_chat_returns_502_when_groq_fails(created_conversation, monkeypatch):
    conversation, headers = created_conversation

    def _broken(messages, tools=None):
        request = httpx.Request("POST", "https://api.groq.com/openai/v1/chat/completions")
        raise GroqAPIError("boom", request, body=None)

    monkeypatch.setattr(main, "get_chat_completion", _broken)

    response = client.post(f"/conversations/{conversation['id']}/chat", json={"message": "hola"}, headers=headers)
    assert response.status_code == 502

    # el mensaje del usuario sí debe quedar guardado aunque Groq falle
    detail = client.get(f"/conversations/{conversation['id']}", headers=headers).json()
    assert [(m["role"], m["content"]) for m in detail["messages"]] == [("user", "hola")]


# --- Function calling: Groq pide ejecutar una función de verdad -------------


def test_chat_executes_create_task_tool_call(created_conversation, fake_groq):
    conversation, headers = created_conversation
    fake_groq.responses = [
        _fake_message(
            tool_calls=[_fake_tool_call("call_1", "create_task", {"title": "Comprar pan", "priority": "high"})]
        ),
        _fake_message(content="Listo, he creado la tarea de comprar pan."),
    ]

    response = client.post(
        f"/conversations/{conversation['id']}/chat",
        json={"message": "crea una tarea para comprar pan, prioridad alta"},
        headers=headers,
    )
    assert response.status_code == 200
    assert response.json()["content"] == "Listo, he creado la tarea de comprar pan."

    tasks = client.get("/tasks", headers=headers).json()
    created = [t for t in tasks if t["title"] == "Comprar pan"]
    assert len(created) == 1
    assert created[0]["priority"] == "high"

    # lo que vuelve a Groq como mensaje role="tool" es el resultado real (con el
    # id de verdad que asignó la DB), no un texto inventado por el propio modelo
    tool_result = json.loads(fake_groq.calls[1][-1]["content"])
    assert tool_result["id"] == created[0]["id"]
    assert tool_result["title"] == "Comprar pan"

    client.delete(f"/tasks/{created[0]['id']}", headers=headers)


def test_chat_executes_update_task_tool_call(created_conversation, fake_groq):
    conversation, headers = created_conversation
    task = client.post("/tasks", json={"title": "Tarea para marcar"}, headers=headers).json()

    fake_groq.responses = [
        _fake_message(
            tool_calls=[_fake_tool_call("call_1", "update_task", {"task_id": task["id"], "status": "done"})]
        ),
        _fake_message(content="Marcada como hecha."),
    ]

    response = client.post(
        f"/conversations/{conversation['id']}/chat",
        json={"message": "marca esa tarea como hecha"},
        headers=headers,
    )
    assert response.status_code == 200
    assert response.json()["content"] == "Marcada como hecha."

    updated = client.get(f"/tasks/{task['id']}", headers=headers).json()
    assert updated["status"] == "done"

    client.delete(f"/tasks/{task['id']}", headers=headers)


def test_chat_executes_list_tasks_tool_call(created_conversation, fake_groq):
    conversation, headers = created_conversation
    task = client.post("/tasks", json={"title": "Tarea listada"}, headers=headers).json()

    fake_groq.responses = [
        _fake_message(tool_calls=[_fake_tool_call("call_1", "list_tasks", {})]),
        _fake_message(content="Tienes una tarea pendiente."),
    ]

    response = client.post(
        f"/conversations/{conversation['id']}/chat", json={"message": "¿qué tareas tengo?"}, headers=headers
    )
    assert response.status_code == 200

    tool_result = json.loads(fake_groq.calls[1][-1]["content"])
    assert any(t["title"] == "Tarea listada" for t in tool_result)

    client.delete(f"/tasks/{task['id']}", headers=headers)


def test_chat_executes_delete_task_tool_call(created_conversation, fake_groq):
    conversation, headers = created_conversation
    task = client.post("/tasks", json={"title": "Tarea para borrar"}, headers=headers).json()

    fake_groq.responses = [
        _fake_message(tool_calls=[_fake_tool_call("call_1", "delete_task", {"task_id": task["id"]})]),
        _fake_message(content="Borrada."),
    ]

    response = client.post(
        f"/conversations/{conversation['id']}/chat",
        json={"message": "borra esa tarea"},
        headers=headers,
    )
    assert response.status_code == 200
    assert response.json()["content"] == "Borrada."

    assert client.get(f"/tasks/{task['id']}", headers=headers).status_code == 404

    tool_result = json.loads(fake_groq.calls[1][-1]["content"])
    assert tool_result == {"deleted": True, "task_id": task["id"]}


def test_chat_tool_call_with_unknown_task_id_returns_error_to_model(created_conversation, fake_groq):
    conversation, headers = created_conversation
    fake_groq.responses = [
        _fake_message(
            tool_calls=[
                _fake_tool_call("call_1", "update_task", {"task_id": str(uuid.uuid4()), "status": "done"})
            ]
        ),
        _fake_message(content="No encontré esa tarea."),
    ]

    response = client.post(
        f"/conversations/{conversation['id']}/chat",
        json={"message": "marca la tarea X como hecha"},
        headers=headers,
    )
    # la petición HTTP en sí sale bien (200): el error de "no existe" se lo
    # cuenta el tool-result a Groq, no se propaga como fallo de la API
    assert response.status_code == 200
    assert response.json()["content"] == "No encontré esa tarea."

    tool_result = json.loads(fake_groq.calls[1][-1]["content"])
    assert "error" in tool_result


def test_chat_tool_call_cannot_touch_another_users_task(created_conversation, other_user_headers, fake_groq):
    conversation, headers = created_conversation
    other_task = client.post(
        "/tasks", json={"title": "Tarea de otro usuario"}, headers=other_user_headers
    ).json()

    fake_groq.responses = [
        _fake_message(
            tool_calls=[
                _fake_tool_call("call_1", "update_task", {"task_id": other_task["id"], "status": "done"})
            ]
        ),
        _fake_message(content="No encontré esa tarea."),
    ]

    client.post(
        f"/conversations/{conversation['id']}/chat", json={"message": "marca esa tarea como hecha"}, headers=headers
    )

    tool_result = json.loads(fake_groq.calls[1][-1]["content"])
    assert "error" in tool_result

    unchanged = client.get(f"/tasks/{other_task['id']}", headers=other_user_headers).json()
    assert unchanged["status"] == "pending"

    client.delete(f"/tasks/{other_task['id']}", headers=other_user_headers)


def test_chat_delete_task_tool_call_cannot_touch_another_users_task(
    created_conversation, other_user_headers, fake_groq
):
    conversation, headers = created_conversation
    other_task = client.post(
        "/tasks", json={"title": "Tarea de otro usuario"}, headers=other_user_headers
    ).json()

    fake_groq.responses = [
        _fake_message(tool_calls=[_fake_tool_call("call_1", "delete_task", {"task_id": other_task["id"]})]),
        _fake_message(content="No encontré esa tarea."),
    ]

    client.post(
        f"/conversations/{conversation['id']}/chat", json={"message": "borra esa tarea"}, headers=headers
    )

    tool_result = json.loads(fake_groq.calls[1][-1]["content"])
    assert "error" in tool_result

    # la tarea de verdad sigue existiendo -- no se borró nada
    unchanged = client.get(f"/tasks/{other_task['id']}", headers=other_user_headers)
    assert unchanged.status_code == 200

    client.delete(f"/tasks/{other_task['id']}", headers=other_user_headers)


def test_chat_executes_create_event_tool_call(created_conversation, fake_groq):
    conversation, headers = created_conversation
    fake_groq.responses = [
        _fake_message(
            tool_calls=[
                _fake_tool_call(
                    "call_1",
                    "create_event",
                    {
                        "title": "Dentista",
                        "start_time": "2099-01-01T10:00:00Z",
                        "end_time": "2099-01-01T11:00:00Z",
                    },
                )
            ]
        ),
        _fake_message(content="Listo, he creado el evento del dentista."),
    ]

    response = client.post(
        f"/conversations/{conversation['id']}/chat",
        json={"message": "crea un evento para ir al dentista mañana a las 10"},
        headers=headers,
    )
    assert response.status_code == 200
    assert response.json()["content"] == "Listo, he creado el evento del dentista."

    events = client.get("/events", headers=headers).json()
    created = [e for e in events if e["title"] == "Dentista"]
    assert len(created) == 1

    tool_result = json.loads(fake_groq.calls[1][-1]["content"])
    assert tool_result["id"] == created[0]["id"]

    client.delete(f"/events/{created[0]['id']}", headers=headers)


def test_chat_executes_update_event_tool_call(created_conversation, fake_groq):
    conversation, headers = created_conversation
    event = client.post(
        "/events",
        json={
            "title": "Evento para mover",
            "start_time": "2099-01-01T10:00:00Z",
            "end_time": "2099-01-01T11:00:00Z",
        },
        headers=headers,
    ).json()

    fake_groq.responses = [
        _fake_message(
            tool_calls=[
                _fake_tool_call(
                    "call_1",
                    "update_event",
                    {"event_id": event["id"], "start_time": "2099-01-02T10:00:00Z", "end_time": "2099-01-02T11:00:00Z"},
                )
            ]
        ),
        _fake_message(content="Movido al día siguiente."),
    ]

    response = client.post(
        f"/conversations/{conversation['id']}/chat",
        json={"message": "mueve ese evento un día"},
        headers=headers,
    )
    assert response.status_code == 200
    assert response.json()["content"] == "Movido al día siguiente."

    updated = client.get(f"/events/{event['id']}", headers=headers).json()
    assert updated["start_time"].startswith("2099-01-02")

    client.delete(f"/events/{event['id']}", headers=headers)


def test_chat_update_event_tool_call_rejects_invalid_time_range(created_conversation, fake_groq):
    conversation, headers = created_conversation
    event = client.post(
        "/events",
        json={
            "title": "Evento con rango inválido",
            "start_time": "2099-01-01T10:00:00Z",
            "end_time": "2099-01-01T11:00:00Z",
        },
        headers=headers,
    ).json()

    fake_groq.responses = [
        _fake_message(
            tool_calls=[
                _fake_tool_call("call_1", "update_event", {"event_id": event["id"], "end_time": "2099-01-01T09:00:00Z"})
            ]
        ),
        _fake_message(content="Ese rango no es válido."),
    ]

    client.post(
        f"/conversations/{conversation['id']}/chat", json={"message": "cambia el fin del evento"}, headers=headers
    )

    tool_result = json.loads(fake_groq.calls[1][-1]["content"])
    assert "error" in tool_result

    unchanged = client.get(f"/events/{event['id']}", headers=headers).json()
    assert unchanged["end_time"] == "2099-01-01T11:00:00Z"

    client.delete(f"/events/{event['id']}", headers=headers)


def test_chat_executes_list_events_tool_call(created_conversation, fake_groq):
    conversation, headers = created_conversation
    event = client.post(
        "/events",
        json={
            "title": "Evento listado",
            "start_time": "2099-01-01T10:00:00Z",
            "end_time": "2099-01-01T11:00:00Z",
        },
        headers=headers,
    ).json()

    fake_groq.responses = [
        _fake_message(tool_calls=[_fake_tool_call("call_1", "list_events", {})]),
        _fake_message(content="Tienes un evento próximo."),
    ]

    response = client.post(
        f"/conversations/{conversation['id']}/chat", json={"message": "¿qué eventos tengo?"}, headers=headers
    )
    assert response.status_code == 200

    tool_result = json.loads(fake_groq.calls[1][-1]["content"])
    assert any(e["title"] == "Evento listado" for e in tool_result)

    client.delete(f"/events/{event['id']}", headers=headers)


def test_chat_executes_delete_event_tool_call(created_conversation, fake_groq):
    conversation, headers = created_conversation
    event = client.post(
        "/events",
        json={
            "title": "Evento para borrar",
            "start_time": "2099-01-01T10:00:00Z",
            "end_time": "2099-01-01T11:00:00Z",
        },
        headers=headers,
    ).json()

    fake_groq.responses = [
        _fake_message(tool_calls=[_fake_tool_call("call_1", "delete_event", {"event_id": event["id"]})]),
        _fake_message(content="Borrado."),
    ]

    response = client.post(
        f"/conversations/{conversation['id']}/chat", json={"message": "borra ese evento"}, headers=headers
    )
    assert response.status_code == 200
    assert response.json()["content"] == "Borrado."

    assert client.get(f"/events/{event['id']}", headers=headers).status_code == 404

    tool_result = json.loads(fake_groq.calls[1][-1]["content"])
    assert tool_result == {"deleted": True, "event_id": event["id"]}


def test_chat_event_tool_call_with_unknown_event_id_returns_error_to_model(created_conversation, fake_groq):
    fake_groq.responses = [
        _fake_message(
            tool_calls=[_fake_tool_call("call_1", "delete_event", {"event_id": str(uuid.uuid4())})]
        ),
        _fake_message(content="No encontré ese evento."),
    ]
    conversation, headers = created_conversation

    response = client.post(
        f"/conversations/{conversation['id']}/chat", json={"message": "borra el evento X"}, headers=headers
    )
    assert response.status_code == 200
    assert response.json()["content"] == "No encontré ese evento."

    tool_result = json.loads(fake_groq.calls[1][-1]["content"])
    assert "error" in tool_result


def test_chat_event_tool_call_cannot_touch_another_users_event(created_conversation, other_user_headers, fake_groq):
    conversation, headers = created_conversation
    other_event = client.post(
        "/events",
        json={
            "title": "Evento de otro usuario",
            "start_time": "2099-01-01T10:00:00Z",
            "end_time": "2099-01-01T11:00:00Z",
        },
        headers=other_user_headers,
    ).json()

    fake_groq.responses = [
        _fake_message(
            tool_calls=[_fake_tool_call("call_1", "delete_event", {"event_id": other_event["id"]})]
        ),
        _fake_message(content="No encontré ese evento."),
    ]

    client.post(
        f"/conversations/{conversation['id']}/chat", json={"message": "borra ese evento"}, headers=headers
    )

    tool_result = json.loads(fake_groq.calls[1][-1]["content"])
    assert "error" in tool_result

    unchanged = client.get(f"/events/{other_event['id']}", headers=other_user_headers)
    assert unchanged.status_code == 200

    client.delete(f"/events/{other_event['id']}", headers=other_user_headers)


def test_chat_executes_create_goal_tool_call(created_conversation, fake_groq):
    conversation, headers = created_conversation
    fake_groq.responses = [
        _fake_message(
            tool_calls=[_fake_tool_call("call_1", "create_goal", {"title": "Correr una maratón"})]
        ),
        _fake_message(content="Listo, he creado el objetivo de correr una maratón."),
    ]

    response = client.post(
        f"/conversations/{conversation['id']}/chat",
        json={"message": "crea un objetivo para correr una maratón"},
        headers=headers,
    )
    assert response.status_code == 200
    assert response.json()["content"] == "Listo, he creado el objetivo de correr una maratón."

    goals = client.get("/goals", headers=headers).json()
    created = [g for g in goals if g["title"] == "Correr una maratón"]
    assert len(created) == 1

    tool_result = json.loads(fake_groq.calls[1][-1]["content"])
    assert tool_result["id"] == created[0]["id"]

    client.delete(f"/goals/{created[0]['id']}", headers=headers)


def test_chat_executes_update_goal_tool_call(created_conversation, fake_groq):
    conversation, headers = created_conversation
    goal = client.post("/goals", json={"title": "Objetivo para editar"}, headers=headers).json()

    fake_groq.responses = [
        _fake_message(
            tool_calls=[
                _fake_tool_call("call_1", "update_goal", {"goal_id": goal["id"], "title": "Objetivo editado"})
            ]
        ),
        _fake_message(content="Objetivo actualizado."),
    ]

    response = client.post(
        f"/conversations/{conversation['id']}/chat",
        json={"message": "cambia el título de ese objetivo"},
        headers=headers,
    )
    assert response.status_code == 200
    assert response.json()["content"] == "Objetivo actualizado."

    updated = client.get(f"/goals/{goal['id']}", headers=headers).json()
    assert updated["title"] == "Objetivo editado"

    client.delete(f"/goals/{goal['id']}", headers=headers)


def test_chat_executes_list_goals_tool_call(created_conversation, fake_groq):
    conversation, headers = created_conversation
    goal = client.post("/goals", json={"title": "Objetivo listado"}, headers=headers).json()

    fake_groq.responses = [
        _fake_message(tool_calls=[_fake_tool_call("call_1", "list_goals", {})]),
        _fake_message(content="Tienes un objetivo."),
    ]

    response = client.post(
        f"/conversations/{conversation['id']}/chat", json={"message": "¿qué objetivos tengo?"}, headers=headers
    )
    assert response.status_code == 200

    tool_result = json.loads(fake_groq.calls[1][-1]["content"])
    assert any(g["title"] == "Objetivo listado" for g in tool_result)

    client.delete(f"/goals/{goal['id']}", headers=headers)


def test_chat_executes_delete_goal_tool_call(created_conversation, fake_groq):
    conversation, headers = created_conversation
    goal = client.post("/goals", json={"title": "Objetivo para borrar"}, headers=headers).json()

    fake_groq.responses = [
        _fake_message(tool_calls=[_fake_tool_call("call_1", "delete_goal", {"goal_id": goal["id"]})]),
        _fake_message(content="Borrado."),
    ]

    response = client.post(
        f"/conversations/{conversation['id']}/chat", json={"message": "borra ese objetivo"}, headers=headers
    )
    assert response.status_code == 200
    assert response.json()["content"] == "Borrado."

    assert client.get(f"/goals/{goal['id']}", headers=headers).status_code == 404

    tool_result = json.loads(fake_groq.calls[1][-1]["content"])
    assert tool_result == {"deleted": True, "goal_id": goal["id"]}


def test_chat_goal_tool_call_with_unknown_goal_id_returns_error_to_model(created_conversation, fake_groq):
    fake_groq.responses = [
        _fake_message(tool_calls=[_fake_tool_call("call_1", "delete_goal", {"goal_id": str(uuid.uuid4())})]),
        _fake_message(content="No encontré ese objetivo."),
    ]
    conversation, headers = created_conversation

    response = client.post(
        f"/conversations/{conversation['id']}/chat", json={"message": "borra el objetivo X"}, headers=headers
    )
    assert response.status_code == 200
    assert response.json()["content"] == "No encontré ese objetivo."

    tool_result = json.loads(fake_groq.calls[1][-1]["content"])
    assert "error" in tool_result


def test_chat_goal_tool_call_cannot_touch_another_users_goal(created_conversation, other_user_headers, fake_groq):
    conversation, headers = created_conversation
    other_goal = client.post(
        "/goals", json={"title": "Objetivo de otro usuario"}, headers=other_user_headers
    ).json()

    fake_groq.responses = [
        _fake_message(tool_calls=[_fake_tool_call("call_1", "delete_goal", {"goal_id": other_goal["id"]})]),
        _fake_message(content="No encontré ese objetivo."),
    ]

    client.post(
        f"/conversations/{conversation['id']}/chat", json={"message": "borra ese objetivo"}, headers=headers
    )

    tool_result = json.loads(fake_groq.calls[1][-1]["content"])
    assert "error" in tool_result

    unchanged = client.get(f"/goals/{other_goal['id']}", headers=other_user_headers)
    assert unchanged.status_code == 200

    client.delete(f"/goals/{other_goal['id']}", headers=other_user_headers)


def test_chat_create_task_tool_call_with_goal_id_links_task_to_goal(created_conversation, fake_groq):
    conversation, headers = created_conversation
    goal = client.post("/goals", json={"title": "Objetivo con tarea"}, headers=headers).json()

    fake_groq.responses = [
        _fake_message(
            tool_calls=[
                _fake_tool_call("call_1", "create_task", {"title": "Tarea del objetivo", "goal_id": goal["id"]})
            ]
        ),
        _fake_message(content="Tarea creada y agrupada bajo el objetivo."),
    ]

    client.post(
        f"/conversations/{conversation['id']}/chat",
        json={"message": "crea una tarea para ese objetivo"},
        headers=headers,
    )

    tasks = client.get("/tasks", headers=headers).json()
    created = [t for t in tasks if t["title"] == "Tarea del objetivo"]
    assert len(created) == 1
    assert created[0]["goal_id"] == goal["id"]

    client.delete(f"/tasks/{created[0]['id']}", headers=headers)
    client.delete(f"/goals/{goal['id']}", headers=headers)


def test_chat_create_task_tool_call_with_unknown_goal_id_returns_error_to_model(created_conversation, fake_groq):
    conversation, headers = created_conversation
    fake_groq.responses = [
        _fake_message(
            tool_calls=[
                _fake_tool_call(
                    "call_1", "create_task", {"title": "Tarea huérfana", "goal_id": str(uuid.uuid4())}
                )
            ]
        ),
        _fake_message(content="No encontré ese objetivo."),
    ]

    client.post(
        f"/conversations/{conversation['id']}/chat",
        json={"message": "crea una tarea para un objetivo que no existe"},
        headers=headers,
    )

    tool_result = json.loads(fake_groq.calls[1][-1]["content"])
    assert "error" in tool_result

    tasks = client.get("/tasks", headers=headers).json()
    assert all(t["title"] != "Tarea huérfana" for t in tasks)


def test_chat_stops_after_max_tool_rounds(created_conversation, fake_groq):
    conversation, headers = created_conversation
    # Groq pidiendo tool calls sin parar, sin responder nunca en texto -- no debe
    # colgar la petición ni reventar, solo parar tras MAX_TOOL_ROUNDS intentos.
    fake_groq.responses = [
        _fake_message(tool_calls=[_fake_tool_call(f"call_{i}", "list_tasks", {})]) for i in range(10)
    ]

    response = client.post(f"/conversations/{conversation['id']}/chat", json={"message": "hola"}, headers=headers)

    assert response.status_code == 200
    assert len(fake_groq.calls) == main.MAX_TOOL_ROUNDS
    assert response.json()["content"] == "No he podido completar la petición, inténtalo de nuevo."
