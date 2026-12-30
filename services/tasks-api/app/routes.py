import functools
import hmac

from flask import Blueprint, current_app, jsonify, request

bp = Blueprint("tasks", __name__)


def _authorized(token: str) -> bool:
    scheme, _, value = request.headers.get("Authorization", "").partition(" ")
    if scheme.lower() != "bearer":
        return False
    try:
        # Werkzeug hands header text over as latin-1 of the raw bytes.
        given = value.encode("latin-1")
    except UnicodeEncodeError:
        given = value.encode("utf-8")
    return hmac.compare_digest(given, token.encode("utf-8"))


def require_token(view):
    """Bearer check for one view. No check when API_TOKEN is unset or empty."""

    @functools.wraps(view)
    def wrapper(*args, **kwargs):
        token = current_app.config["API_TOKEN"]
        if token and not _authorized(token):
            response = jsonify(error="unauthorized")
            response.status_code = 401
            response.headers["WWW-Authenticate"] = "Bearer"
            return response
        return view(*args, **kwargs)

    return wrapper


@bp.get("/health")
def health():
    return jsonify(status="ok")


@bp.get("/livez")
def livez():
    return jsonify(status="ok")


@bp.get("/readyz")
def readyz():
    config = current_app.config
    if config["CLOCK"]() - config["STARTED_AT"] < config["READY_AFTER"]:
        return jsonify(status="starting"), 503
    return jsonify(status="ready")


@bp.get("/tasks")
def list_tasks():
    return jsonify(current_app.config["STORE"].list())


@bp.post("/tasks")
@require_token
def create_task():
    data = request.get_json(silent=True)
    title = data.get("title") if isinstance(data, dict) else None
    if not isinstance(title, str) or not title.strip():
        return jsonify(error="title is required"), 400

    normalized_title = current_app.config["NORMALIZER"].normalize(title)
    if normalized_title is None:
        task = current_app.config["STORE"].add(title, normalized=False)
    else:
        task = current_app.config["STORE"].add(normalized_title, normalized=True)
    return jsonify(task), 201


@bp.get("/tasks/<int:task_id>")
def get_task(task_id):
    task = current_app.config["STORE"].get(task_id)
    if task is None:
        return jsonify(error="task not found"), 404
    return jsonify(task)


@bp.delete("/tasks/<int:task_id>")
@require_token
def delete_task(task_id):
    if not current_app.config["STORE"].delete(task_id):
        return jsonify(error="task not found"), 404
    return "", 204
