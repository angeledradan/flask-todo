from flask import Blueprint, jsonify, request, abort

tasks_bp = Blueprint("tasks_api", __name__, url_prefix="/api/tasks")


def get_db_and_task():
    from app import db, Task
    return db, Task


def task_to_dict(task):
    return {
        "id":          task.id,
        "title":       task.title,
        "description": task.description,
        "status":      task.status,
        "due_date":    task.due_date.isoformat() if task.due_date else None,
        "created_at":  task.created_at.isoformat(),
        "updated_at":  task.updated_at.isoformat(),
    }


def validate_status(value):
    allowed = {"open", "in_progress", "done"}
    if value not in allowed:
        abort(400, description=f"'status' must be one of {sorted(allowed)}.")
    return value


def _parse_date(value):
    if not value:
        return None
    from datetime import date
    try:
        return date.fromisoformat(value)
    except (ValueError, TypeError):
        abort(400, description="'due_date' must be in ISO 8601 format (YYYY-MM-DD).")


@tasks_bp.route("", methods=["GET"])
def list_tasks():
    from app import app as flask_app, db, Task
    with flask_app.app_context():
        status_filter = request.args.get("status")
        query = Task.query
        if status_filter:
            validate_status(status_filter)
            query = query.filter_by(status=status_filter)
        tasks = query.order_by(Task.created_at.desc()).all()
        return jsonify([task_to_dict(t) for t in tasks]), 200


@tasks_bp.route("", methods=["POST"])
def create_task():
    from app import app as flask_app, db, Task
    with flask_app.app_context():
        data = request.get_json(silent=True)
        if not data:
            abort(400, description="Request body must be valid JSON.")
        title = data.get("title", "").strip()
        if not title:
            abort(400, description="'title' is required and cannot be blank.")
        task = Task(
            title=title,
            description=data.get("description", "").strip() or None,
            status=validate_status(data.get("status", "open")),
            due_date=_parse_date(data.get("due_date")),
        )
        db.session.add(task)
        db.session.commit()
        return jsonify(task_to_dict(task)), 201


@tasks_bp.route("/<int:task_id>", methods=["GET"])
def get_task(task_id):
    from app import app as flask_app, Task
    with flask_app.app_context():
        task = Task.query.get_or_404(task_id, description=f"Task {task_id} not found.")
        return jsonify(task_to_dict(task)), 200


@tasks_bp.route("/<int:task_id>", methods=["PUT"])
def update_task(task_id):
    from app import app as flask_app, db, Task
    with flask_app.app_context():
        task = Task.query.get_or_404(task_id, description=f"Task {task_id} not found.")
        data = request.get_json(silent=True)
        if not data:
            abort(400, description="Request body must be valid JSON.")
        title = data.get("title", "").strip()
        if not title:
            abort(400, description="'title' is required and cannot be blank.")
        task.title       = title
        task.description = data.get("description", "").strip() or None
        task.status      = validate_status(data.get("status", "open"))
        task.due_date    = _parse_date(data.get("due_date"))
        db.session.commit()
        return jsonify(task_to_dict(task)), 200


@tasks_bp.route("/<int:task_id>", methods=["PATCH"])
def partial_update_task(task_id):
    from app import app as flask_app, db, Task
    with flask_app.app_context():
        task = Task.query.get_or_404(task_id, description=f"Task {task_id} not found.")
        data = request.get_json(silent=True)
        if not data:
            abort(400, description="Request body must be valid JSON.")
        if "title" in data:
            title = data["title"].strip()
            if not title:
                abort(400, description="'title' cannot be blank.")
            task.title = title
        if "description" in data:
            task.description = data["description"].strip() or None
        if "status" in data:
            task.status = validate_status(data["status"])
        if "due_date" in data:
            task.due_date = _parse_date(data["due_date"])
        db.session.commit()
        return jsonify(task_to_dict(task)), 200


@tasks_bp.route("/<int:task_id>", methods=["DELETE"])
def delete_task(task_id):
    from app import app as flask_app, db, Task
    with flask_app.app_context():
        task = Task.query.get_or_404(task_id, description=f"Task {task_id} not found.")
        db.session.delete(task)
        db.session.commit()
        return jsonify({"message": f"Task {task_id} deleted."}), 200


@tasks_bp.errorhandler(400)
def bad_request(e):
    return jsonify({"error": "Bad Request", "message": str(e.description)}), 400


@tasks_bp.errorhandler(404)
def not_found(e):
    return jsonify({"error": "Not Found", "message": str(e.description)}), 404


@tasks_bp.errorhandler(405)
def method_not_allowed(e):
    return jsonify({"error": "Method Not Allowed", "message": str(e.description)}), 405