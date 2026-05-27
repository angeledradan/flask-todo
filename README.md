# Task Manager REST API — Feature Branch

**Original repository:** [patrickloeber/flask-todo](https://github.com/patrickloeber/flask-todo)  
**Feature branch:** `feature/rest-api-tasks`

---

## What the original app does

`patrickloeber/flask-todo` is a minimal Flask to-do list application (created 2020).  
It uses Flask-SQLAlchemy with an SQLite backend and Jinja2 templates.  
Users can add, view, and delete todos through an HTML interface — but there is **no API layer**.

---

## What I added

A complete **RESTful JSON API** for task management, living in `app/api/tasks.py`
and registered as a Blueprint under `/api/tasks`.

### New/modified files

| File | Change |
|---|---|
| `app/api/__init__.py` | New package |
| `app/api/tasks.py` | New — all 6 API endpoints |
| `app/models.py` | Added `status`, `description`, `due_date`, `created_at`, `updated_at` columns |
| `app/__init__.py` | Registered `tasks_bp` blueprint |
| `tests/test_tasks_api.py` | New — 100 % coverage test suite |
| `openapi.yaml` | New — OpenAPI 3.0 specification |
| `requirements.txt` | Added `pytest`, `pytest-cov`, `flasgger` |

---

## API endpoints

| Method | URL | Description | Success code |
|--------|-----|-------------|-------------|
| GET | `/api/tasks` | List all tasks (optional `?status=`) | 200 |
| POST | `/api/tasks` | Create a task | 201 |
| GET | `/api/tasks/<id>` | Get one task | 200 |
| PUT | `/api/tasks/<id>` | Full update | 200 |
| PATCH | `/api/tasks/<id>` | Partial update | 200 |
| DELETE | `/api/tasks/<id>` | Delete a task | 200 |

### Task JSON shape

```json
{
  "id":          1,
  "title":       "Buy groceries",
  "description": null,
  "status":      "open",
  "due_date":    "2025-12-31",
  "created_at":  "2025-01-15T10:23:00",
  "updated_at":  "2025-01-15T10:23:00"
}
```

`status` must be one of: `open`, `in_progress`, `done`.

### Example curl calls

```bash
# List all tasks
curl http://localhost:5000/api/tasks

# Create
curl -X POST http://localhost:5000/api/tasks \
  -H "Content-Type: application/json" \
  -d '{"title":"Read chapter 5","status":"open"}'

# Mark done (partial update)
curl -X PATCH http://localhost:5000/api/tasks/1 \
  -H "Content-Type: application/json" \
  -d '{"status":"done"}'

# Delete
curl -X DELETE http://localhost:5000/api/tasks/1
```

---

## Setup

```bash
# 1. Clone your fork and switch to the feature branch
git clone https://github.com/<you>/flask-todo.git
cd flask-todo
git checkout feature/rest-api-tasks

# 2. Install dependencies
pip install -r requirements.txt

# 3. Apply migrations (adds the new columns)
flask db migrate -m "add api columns to task"
flask db upgrade

# 4. Run the app
flask run
```

---

## Running tests

```bash
pytest tests/test_tasks_api.py -v --cov=app.api.tasks --cov-report=term-missing
```

Expected output: **all tests pass, 100 % coverage**.

---

## API documentation

Open `openapi.yaml` in [Swagger Editor](https://editor.swagger.io) or run Flasgger locally:

```bash
pip install flasgger
# Flasgger auto-detects openapi.yaml if placed in the project root
flask run
# Then visit http://localhost:5000/apidocs
```

---

## Design decisions

- **Blueprint** — keeps API code isolated from the existing web routes; zero changes to HTML templates.
- **HTTP status codes** — 201 for creation, 400 for validation errors, 404 for missing resources, 200 for all other successes.
- **PATCH vs PUT** — PUT is a full replacement (all fields required); PATCH only updates supplied fields. Both are implemented.
- **In-memory SQLite for tests** — no external database needed; each test run starts fresh.
- **No auth** — out of scope for this assignment; the original app also has no auth.
