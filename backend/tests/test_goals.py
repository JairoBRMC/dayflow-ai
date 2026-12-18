import uuid

import pytest
from fastapi.testclient import TestClient

from main import app

client = TestClient(app)

VALID_PAYLOAD = {"title": "Aprender a tocar guitarra", "target_date": "2099-01-01"}


@pytest.fixture
def created_goal(auth_headers):
    """Crea un goal real contra la base de datos y lo borra al terminar el test."""
    response = client.post("/goals", json=VALID_PAYLOAD, headers=auth_headers)
    assert response.status_code == 200
    goal = response.json()
    yield goal, auth_headers
    client.delete(f"/goals/{goal['id']}", headers=auth_headers)


def test_create_goal_requires_auth():
    response = client.post("/goals", json=VALID_PAYLOAD)
    assert response.status_code == 401


def test_create_goal_ok(created_goal):
    goal, _headers = created_goal
    assert goal["title"] == VALID_PAYLOAD["title"]
    assert goal["target_date"] == VALID_PAYLOAD["target_date"]
    assert goal["description"] is None


def test_create_goal_without_target_date_ok(auth_headers):
    response = client.post("/goals", json={"title": "Sin fecha"}, headers=auth_headers)
    assert response.status_code == 200
    goal = response.json()
    assert goal["target_date"] is None
    client.delete(f"/goals/{goal['id']}", headers=auth_headers)


def test_list_goals_includes_created_goal(created_goal):
    goal, headers = created_goal
    response = client.get("/goals", headers=headers)
    assert response.status_code == 200
    ids = [g["id"] for g in response.json()]
    assert goal["id"] in ids


def test_get_goal_ok(created_goal):
    goal, headers = created_goal
    response = client.get(f"/goals/{goal['id']}", headers=headers)
    assert response.status_code == 200
    assert response.json()["id"] == goal["id"]


def test_get_goal_not_found_returns_404(auth_headers):
    response = client.get(f"/goals/{uuid.uuid4()}", headers=auth_headers)
    assert response.status_code == 404


def test_update_goal_ok(created_goal):
    goal, headers = created_goal
    response = client.put(f"/goals/{goal['id']}", json={"title": "Aprender guitarra clásica"}, headers=headers)
    assert response.status_code == 200
    body = response.json()
    assert body["title"] == "Aprender guitarra clásica"
    # los campos no enviados no deberían tocarse
    assert body["target_date"] == goal["target_date"]


def test_update_goal_not_found_returns_404(auth_headers):
    response = client.put(f"/goals/{uuid.uuid4()}", json={"title": "no existe"}, headers=auth_headers)
    assert response.status_code == 404


def test_delete_goal_ok(auth_headers):
    created = client.post("/goals", json=VALID_PAYLOAD, headers=auth_headers).json()

    response = client.delete(f"/goals/{created['id']}", headers=auth_headers)
    assert response.status_code == 204

    assert client.get(f"/goals/{created['id']}", headers=auth_headers).status_code == 404


def test_delete_goal_not_found_returns_404(auth_headers):
    response = client.delete(f"/goals/{uuid.uuid4()}", headers=auth_headers)
    assert response.status_code == 404


def test_delete_goal_unlinks_its_tasks_instead_of_deleting_them(created_goal):
    goal, headers = created_goal
    task = client.post("/tasks", json={"title": "Practicar escalas", "goal_id": goal["id"]}, headers=headers).json()
    assert task["goal_id"] == goal["id"]

    client.delete(f"/goals/{goal['id']}", headers=headers)

    # la tarea sigue existiendo, solo que sin goal (ondelete="SET NULL")
    unlinked = client.get(f"/tasks/{task['id']}", headers=headers)
    assert unlinked.status_code == 200
    assert unlinked.json()["goal_id"] is None

    client.delete(f"/tasks/{task['id']}", headers=headers)


def test_cannot_access_another_users_goal(created_goal, other_user_headers):
    goal, _owner_headers = created_goal
    assert client.get(f"/goals/{goal['id']}", headers=other_user_headers).status_code == 404
    assert (
        client.put(
            f"/goals/{goal['id']}", json={"title": "hackeado"}, headers=other_user_headers
        ).status_code
        == 404
    )
    assert client.delete(f"/goals/{goal['id']}", headers=other_user_headers).status_code == 404
    ids = [g["id"] for g in client.get("/goals", headers=other_user_headers).json()]
    assert goal["id"] not in ids
