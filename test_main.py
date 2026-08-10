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
