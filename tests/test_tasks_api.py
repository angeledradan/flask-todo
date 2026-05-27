import json
import pytest
from datetime import date, datetime
from app import app as flask_app, db, Task


@pytest.fixture()
def client():
    flask_app.config["TESTING"] = True
    flask_app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///:memory:"
    with flask_app.app_context():
        db.create_all()
        yield flask_app.test_client()
        db.session.remove()
        db.drop_all()


@pytest.fixture()
def sample_task(client):
    with flask_app.app_context():
        task = Task(title="Buy groceries", status="open")
        db.session.add(task)
        db.session.commit()
        return task.id


def post(client, payload):
    return client.post("/api/tasks",
        data=json.dumps(payload),
        content_type="application/json")


def put(client, tid, payload):
    return client.put(f"/api/tasks/{tid}",
        data=json.dumps(payload),
        content_type="application/json")


def patch(client, tid, payload):
    return client.patch(f"/api/tasks/{tid}",
        data=json.dumps(payload),
        content_type="application/json")


# GET /api/tasks
def test_empty_list(client):
    rv = client.get("/api/tasks")
    assert rv.status_code == 200
    assert rv.get_json() == []


def test_list_returns_tasks(client, sample_task):
    rv = client.get("/api/tasks")
    assert rv.status_code == 200
    assert len(rv.get_json()) == 1


def test_filter_by_status(client):
    with flask_app.app_context():
        db.session.add(Task(title="A", status="open"))
        db.session.add(Task(title="B", status="done"))
        db.session.commit()
    rv = client.get("/api/tasks?status=done")
    assert rv.status_code == 200
    assert all(t["status"] == "done" for t in rv.get_json())


def test_filter_invalid_status(client):
    rv = client.get("/api/tasks?status=bad")
    assert rv.status_code == 400


# POST /api/tasks
def test_create_task(client):
    rv = post(client, {"title": "Walk the dog"})
    assert rv.status_code == 201
    assert rv.get_json()["title"] == "Walk the dog"


def test_create_full_task(client):
    rv = post(client, {
        "title": "Report",
        "description": "Q1",
        "status": "in_progress",
        "due_date": "2025-12-31"
    })
    assert rv.status_code == 201
    data = rv.get_json()
    assert data["due_date"] == "2025-12-31"
    assert data["status"] == "in_progress"


def test_create_missing_title(client):
    rv = post(client, {"description": "no title"})
    assert rv.status_code == 400


def test_create_blank_title(client):
    rv = post(client, {"title": "   "})
    assert rv.status_code == 400


def test_create_invalid_status(client):
    rv = post(client, {"title": "X", "status": "bad"})
    assert rv.status_code == 400


def test_create_invalid_date(client):
    rv = post(client, {"title": "X", "due_date": "not-a-date"})
    assert rv.status_code == 400


def test_create_no_body(client):
    rv = client.post("/api/tasks")
    assert rv.status_code == 400


# GET /api/tasks/<id>
def test_get_task(client, sample_task):
    rv = client.get(f"/api/tasks/{sample_task}")
    assert rv.status_code == 200
    assert rv.get_json()["title"] == "Buy groceries"


def test_get_task_not_found(client):
    rv = client.get("/api/tasks/9999")
    assert rv.status_code == 404


# PUT /api/tasks/<id>
def test_update_task(client, sample_task):
    rv = put(client, sample_task, {"title": "Updated", "status": "done"})
    assert rv.status_code == 200
    assert rv.get_json()["title"] == "Updated"


def test_update_not_found(client):
    rv = put(client, 9999, {"title": "X"})
    assert rv.status_code == 404


def test_update_blank_title(client, sample_task):
    rv = put(client, sample_task, {"title": ""})
    assert rv.status_code == 400


def test_update_no_body(client, sample_task):
    rv = client.put(f"/api/tasks/{sample_task}")
    assert rv.status_code == 400


def test_update_invalid_status(client, sample_task):
    rv = put(client, sample_task, {"title": "X", "status": "nope"})
    assert rv.status_code == 400


# PATCH /api/tasks/<id>
def test_patch_status(client, sample_task):
    rv = patch(client, sample_task, {"status": "done"})
    assert rv.status_code == 200
    assert rv.get_json()["status"] == "done"


def test_patch_title(client, sample_task):
    rv = patch(client, sample_task, {"title": "New title"})
    assert rv.status_code == 200
    assert rv.get_json()["title"] == "New title"


def test_patch_due_date(client, sample_task):
    rv = patch(client, sample_task, {"due_date": "2025-06-01"})
    assert rv.status_code == 200
    assert rv.get_json()["due_date"] == "2025-06-01"


def test_patch_blank_title(client, sample_task):
    rv = patch(client, sample_task, {"title": "  "})
    assert rv.status_code == 400


def test_patch_invalid_status(client, sample_task):
    rv = patch(client, sample_task, {"status": "xyz"})
    assert rv.status_code == 400


def test_patch_invalid_date(client, sample_task):
    rv = patch(client, sample_task, {"due_date": "bad"})
    assert rv.status_code == 400


def test_patch_not_found(client):
    rv = patch(client, 9999, {"status": "done"})
    assert rv.status_code == 404


def test_patch_no_body(client, sample_task):
    rv = client.patch(f"/api/tasks/{sample_task}")
    assert rv.status_code == 400


# DELETE /api/tasks/<id>
def test_delete_task(client, sample_task):
    rv = client.delete(f"/api/tasks/{sample_task}")
    assert rv.status_code == 200
    assert "deleted" in rv.get_json()["message"]


def test_delete_removes_task(client, sample_task):
    client.delete(f"/api/tasks/{sample_task}")
    rv = client.get(f"/api/tasks/{sample_task}")
    assert rv.status_code == 404


def test_delete_not_found(client):
    rv = client.delete("/api/tasks/9999")
    assert rv.status_code == 404


# Response shape
def test_response_fields(client):
    post(client, {"title": "Shape test"})
    task = client.get("/api/tasks").get_json()[0]
    for field in ("id", "title", "description", "status",
                  "due_date", "created_at", "updated_at"):
        assert field in task


def test_dates_are_iso(client):
    post(client, {"title": "Date test", "due_date": "2025-09-15"})
    task = client.get("/api/tasks").get_json()[0]
    datetime.fromisoformat(task["created_at"])
    datetime.fromisoformat(task["updated_at"])
    date.fromisoformat(task["due_date"])