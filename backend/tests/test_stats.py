from datetime import date, datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient

from main import app

client = TestClient(app)


def _iso(dt: datetime) -> str:
    return dt.isoformat().replace("+00:00", "Z")


@pytest.fixture
def created_resources(auth_headers):
    """Colección de tasks/events/goals creados en un test, borrados al terminar."""
    created = {"tasks": [], "events": [], "goals": []}

    def _create_task(**overrides):
        payload = {"title": "Tarea de test", **overrides}
        response = client.post("/tasks", json=payload, headers=auth_headers)
        assert response.status_code == 200
        task = response.json()
        created["tasks"].append(task["id"])
        return task

    def _create_event(**overrides):
        now = datetime.now(timezone.utc)
        payload = {
            "title": "Evento de test",
            "start_time": _iso(now + timedelta(hours=1)),
            "end_time": _iso(now + timedelta(hours=2)),
            **overrides,
        }
        response = client.post("/events", json=payload, headers=auth_headers)
        assert response.status_code == 200
        event = response.json()
        created["events"].append(event["id"])
        return event

    def _create_goal(**overrides):
        payload = {"title": "Objetivo de test", **overrides}
        response = client.post("/goals", json=payload, headers=auth_headers)
        assert response.status_code == 200
        goal = response.json()
        created["goals"].append(goal["id"])
        return goal

    yield _create_task, _create_event, _create_goal

    for task_id in created["tasks"]:
        client.delete(f"/tasks/{task_id}", headers=auth_headers)
    for event_id in created["events"]:
        client.delete(f"/events/{event_id}", headers=auth_headers)
    for goal_id in created["goals"]:
        client.delete(f"/goals/{goal_id}", headers=auth_headers)


def test_stats_requires_auth():
    response = client.get("/stats")
    assert response.status_code == 401


def test_stats_empty_for_new_user(auth_headers):
    response = client.get("/stats", headers=auth_headers)
    assert response.status_code == 200
    stats = response.json()
    assert stats["tasks"] == {
        "total": 0,
        "by_status": {"pending": 0, "in_progress": 0, "done": 0},
        "by_priority": {"low": 0, "medium": 0, "high": 0},
        "overdue": 0,
    }
    assert stats["events"] == {"total": 0, "upcoming": 0, "next_7_days": 0}
    assert stats["goals"] == {"total": 0, "overdue": 0, "with_tasks": 0}


def test_stats_tasks_by_status_and_priority(auth_headers, created_resources):
    create_task, _create_event, _create_goal = created_resources
    create_task(priority="high")
    create_task(priority="high")
    create_task(priority="low")

    done_task = create_task(priority="medium")
    client.put(f"/tasks/{done_task['id']}", json={"status": "done"}, headers=auth_headers)

    stats = client.get("/stats", headers=auth_headers).json()["tasks"]
    assert stats["total"] == 4
    assert stats["by_priority"] == {"low": 1, "medium": 1, "high": 2}
    assert stats["by_status"] == {"pending": 3, "in_progress": 0, "done": 1}


def test_stats_tasks_overdue_excludes_done(auth_headers, created_resources):
    create_task, _create_event, _create_goal = created_resources
    past = (date.today() - timedelta(days=1)).isoformat()
    future = (date.today() + timedelta(days=1)).isoformat()

    create_task(due_date=past)  # pending y vencida -> cuenta
    create_task(due_date=future)  # pending pero no vencida -> no cuenta

    overdue_done = create_task(due_date=past)
    client.put(f"/tasks/{overdue_done['id']}", json={"status": "done"}, headers=auth_headers)  # vencida pero done -> no cuenta

    stats = client.get("/stats", headers=auth_headers).json()["tasks"]
    assert stats["overdue"] == 1


def test_stats_events_upcoming_and_next_7_days(auth_headers, created_resources):
    _create_task, create_event, _create_goal = created_resources
    now = datetime.now(timezone.utc)

    create_event(
        start_time=_iso(now - timedelta(days=2)),
        end_time=_iso(now - timedelta(days=2) + timedelta(hours=1)),
    )  # pasado -> no cuenta como upcoming
    create_event(
        start_time=_iso(now + timedelta(days=2)),
        end_time=_iso(now + timedelta(days=2) + timedelta(hours=1)),
    )  # dentro de 7 días -> upcoming y next_7_days
    create_event(
        start_time=_iso(now + timedelta(days=10)),
        end_time=_iso(now + timedelta(days=10) + timedelta(hours=1)),
    )  # upcoming pero fuera de los próximos 7 días

    stats = client.get("/stats", headers=auth_headers).json()["events"]
    assert stats["total"] == 3
    assert stats["upcoming"] == 2
    assert stats["next_7_days"] == 1


def test_stats_goals_total_overdue_and_with_tasks(auth_headers, created_resources):
    create_task, _create_event, create_goal = created_resources
    past = (date.today() - timedelta(days=1)).isoformat()
    future = (date.today() + timedelta(days=1)).isoformat()

    overdue_goal = create_goal(target_date=past)
    create_goal(target_date=future)
    create_goal()  # sin fecha objetivo, no vencido

    create_task(goal_id=overdue_goal["id"])
    create_task(goal_id=overdue_goal["id"])  # mismo goal -- with_tasks no debe duplicar

    stats = client.get("/stats", headers=auth_headers).json()["goals"]
    assert stats["total"] == 3
    assert stats["overdue"] == 1
    assert stats["with_tasks"] == 1


def test_stats_are_isolated_per_user(auth_headers, other_user_headers, created_resources):
    create_task, create_event, create_goal = created_resources
    create_task()
    create_event()
    create_goal()

    other_stats = client.get("/stats", headers=other_user_headers).json()
    assert other_stats["tasks"]["total"] == 0
    assert other_stats["events"]["total"] == 0
    assert other_stats["goals"]["total"] == 0
