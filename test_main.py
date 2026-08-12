from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient

import main
from main import app

client = TestClient(app)


@pytest.fixture(autouse=True)
def reset_state():
    """The app keeps todos in module-level state, so isolate every test."""
    main.todos.clear()
    main.next_id = 1
    yield
    main.todos.clear()
    main.next_id = 1


def test_health_returns_ok_with_utc_timestamp():
    before = datetime.now(timezone.utc)
    response = client.get("/health")
    after = datetime.now(timezone.utc)

    assert response.status_code == 200

    body = response.json()
    assert body.keys() == {"status", "time"}
    assert body["status"] == "ok"

    # The timestamp must be a UTC ISO 8601 instant from when the request ran.
    timestamp = datetime.fromisoformat(body["time"])
    assert timestamp.tzinfo is not None
    assert timestamp.utcoffset() == timedelta(0)
    assert before <= timestamp <= after


@pytest.mark.parametrize("title", ["", "   ", "\t", "\n", " \t\n "])
def test_create_todo_rejects_blank_title(title):
    response = client.post("/todos", params={"title": title})

    assert response.status_code == 400
    assert response.json()["detail"] == "Title must not be empty or whitespace-only"

    # Nothing was created, and the id counter was not consumed.
    assert client.get("/todos").json() == []
    assert main.next_id == 1


def test_create_todo_still_works_with_non_empty_title():
    response = client.post("/todos", params={"title": "Buy milk"})

    assert response.status_code == 200
    assert response.json() == {"id": 1, "title": "Buy milk", "done": False}

    assert client.get("/todos").json() == [
        {"id": 1, "title": "Buy milk", "done": False}
    ]


def test_create_todo_trims_surrounding_whitespace():
    response = client.post("/todos", params={"title": "  Buy milk  "})

    assert response.status_code == 200
    assert response.json()["title"] == "Buy milk"


def test_rejection_does_not_disturb_later_ids():
    client.post("/todos", params={"title": "  "})
    first = client.post("/todos", params={"title": "Buy milk"})
    second = client.post("/todos", params={"title": "Walk dog"})

    assert first.json()["id"] == 1
    assert second.json()["id"] == 2


def test_clear_todos_deletes_every_todo():
    client.post("/todos", params={"title": "Buy milk"})
    client.post("/todos", params={"title": "Walk dog"})
    client.post("/todos", params={"title": "Write tests"})

    response = client.delete("/todos")

    assert response.status_code == 200
    assert response.json() == {"deleted": 3}

    # The list is genuinely empty afterwards, not just reported as such.
    assert client.get("/todos").json() == []
    assert main.todos == []


def test_clear_todos_on_empty_list_reports_zero():
    response = client.delete("/todos")

    assert response.status_code == 200
    assert response.json() == {"deleted": 0}
    assert client.get("/todos").json() == []


def test_clear_todos_is_idempotent():
    client.post("/todos", params={"title": "Buy milk"})

    assert client.delete("/todos").json() == {"deleted": 1}
    assert client.delete("/todos").json() == {"deleted": 0}


def test_cleared_todos_are_no_longer_retrievable():
    todo_id = client.post("/todos", params={"title": "Buy milk"}).json()["id"]

    client.delete("/todos")

    assert client.get(f"/todos/{todo_id}").status_code == 404
    assert client.delete(f"/todos/{todo_id}").status_code == 404


def test_clear_todos_does_not_recycle_ids():
    first_id = client.post("/todos", params={"title": "Buy milk"}).json()["id"]

    client.delete("/todos")

    # Ids stay monotonic after a clear so a stale id can never address a new todo.
    second_id = client.post("/todos", params={"title": "Walk dog"}).json()["id"]
    assert second_id > first_id


def test_clear_todos_does_not_shadow_single_delete():
    """DELETE /todos and DELETE /todos/{id} must remain distinct routes."""
    keep_id = client.post("/todos", params={"title": "Keep me"}).json()["id"]
    drop_id = client.post("/todos", params={"title": "Drop me"}).json()["id"]

    response = client.delete(f"/todos/{drop_id}")

    assert response.status_code == 200
    assert response.json()["id"] == drop_id
    assert [todo["id"] for todo in client.get("/todos").json()] == [keep_id]


def test_other_endpoints_unaffected():
    todo_id = client.post("/todos", params={"title": "Buy milk"}).json()["id"]

    assert client.get(f"/todos/{todo_id}").json()["title"] == "Buy milk"

    patched = client.patch(f"/todos/{todo_id}", json={"title": "Buy oat milk"})
    assert patched.status_code == 200
    assert patched.json()["title"] == "Buy oat milk"

    completed = client.put(f"/todos/{todo_id}/complete")
    assert completed.status_code == 200
    assert completed.json()["done"] is True

    assert client.get("/todos", params={"done": True}).json() != []
    assert client.get("/todos", params={"done": False}).json() == []

    assert client.delete(f"/todos/{todo_id}").status_code == 200
    assert client.get("/todos").json() == []
