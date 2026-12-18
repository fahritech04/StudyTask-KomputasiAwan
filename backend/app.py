import logging
import os
import secrets
import sys
from pathlib import Path

from flask import Blueprint, Flask, current_app, jsonify, request, send_from_directory

from .accounts import AccountStore
from .errors import ApiError
from .store import STATUSES, Store

FRONTEND = Path(__file__).resolve().parent.parent / "frontend"

# Endpoints that work without a token. Reads are public so the same API can be
# demonstrated from a browser or curl; every write needs a bearer token.
PUBLIC_ENDPOINTS = {"api.health", "api.meta", "api.login", "api.register"}
WRITE_METHODS = {"POST", "PUT", "PATCH", "DELETE"}

api = Blueprint("api", __name__, url_prefix="/api")


def store():
    return current_app.extensions["store"]


def accounts():
    return current_app.extensions["accounts"]


def sessions():
    return current_app.extensions["sessions"]


def json_payload():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        raise ApiError(400, "Body harus berupa objek JSON.")
    return payload


def query_int(name):
    raw = (request.args.get(name) or "").strip()
    if not raw:
        return None
    try:
        value = int(raw)
    except ValueError:
        raise ApiError(400, f"Parameter {name} harus berupa angka.")
    if value <= 0:
        raise ApiError(400, f"Parameter {name} harus lebih besar dari nol.")
    return value


def bearer_token():
    header = request.headers.get("Authorization", "")
    scheme, _, token = header.partition(" ")
    if scheme.lower() != "bearer" or not token.strip():
        return ""
    return token.strip()


def current_account():
    token = bearer_token()
    account_id = sessions().get(token)
    account = accounts().get(account_id) if account_id else None
    if account is None:
        raise ApiError(401, "Sesi tidak valid. Silakan masuk kembali.", code="unauthorized")
    return account


def auth_payload(account):
    token = secrets.token_urlsafe(32)
    sessions()[token] = account["id"]
    return {"token": token, "account": accounts().public(account)}


@api.before_request
def require_token_for_writes():
    if request.method in ("GET", "HEAD", "OPTIONS"):
        return None
    if request.endpoint in PUBLIC_ENDPOINTS:
        return None
    current_account()
    return None


@api.get("/health")
def health():
    return jsonify({"status": "ok"})


@api.get("/meta")
def meta():
    return jsonify(
        {
            "app": "StudyTask",
            "version": current_app.config["APP_VERSION"],
            "environment": current_app.config["ENVIRONMENT"],
        }
    )


@api.post("/auth/register")
def register():
    account = accounts().register(json_payload())
    return jsonify(auth_payload(account)), 201


@api.post("/auth/login")
def login():
    account = accounts().authenticate(json_payload())
    return jsonify(auth_payload(account))


@api.get("/auth/me")
def me():
    return jsonify(accounts().public(current_account()))


@api.post("/auth/logout")
def logout():
    sessions().pop(bearer_token(), None)
    return jsonify({"status": "ok"})


@api.get("/mahasiswa")
def list_mahasiswa():
    return jsonify(store().list_mahasiswa())


@api.post("/mahasiswa")
def create_mahasiswa():
    record = store().create_mahasiswa(json_payload())
    return jsonify(record), 201


@api.get("/mahasiswa/<int:item_id>")
def get_mahasiswa(item_id):
    return jsonify(store().get_mahasiswa(item_id))


@api.put("/mahasiswa/<int:item_id>")
def update_mahasiswa(item_id):
    return jsonify(store().update_mahasiswa(item_id, json_payload()))


@api.delete("/mahasiswa/<int:item_id>")
def delete_mahasiswa(item_id):
    record = store().delete_mahasiswa(item_id)
    return jsonify({"deleted": record["id"]})


@api.get("/mata-kuliah")
def list_mata_kuliah():
    return jsonify(store().list_mata_kuliah())


@api.post("/mata-kuliah")
def create_mata_kuliah():
    record = store().create_mata_kuliah(json_payload())
    return jsonify(record), 201


@api.get("/mata-kuliah/<int:item_id>")
def get_mata_kuliah(item_id):
    return jsonify(store().get_mata_kuliah(item_id))


@api.put("/mata-kuliah/<int:item_id>")
def update_mata_kuliah(item_id):
    return jsonify(store().update_mata_kuliah(item_id, json_payload()))


@api.delete("/mata-kuliah/<int:item_id>")
def delete_mata_kuliah(item_id):
    record = store().delete_mata_kuliah(item_id)
    return jsonify({"deleted": record["id"]})


@api.get("/tugas")
def list_tugas():
    status = (request.args.get("status") or "").strip() or None
    if status is not None and status not in STATUSES:
        raise ApiError(400, "Status tidak dikenal.")
    return jsonify(
        store().list_tugas(
            q=(request.args.get("q") or "").strip() or None,
            status=status,
            id_mata_kuliah=query_int("id_mata_kuliah"),
            id_mahasiswa=query_int("id_mahasiswa"),
        )
    )


@api.post("/tugas")
def create_tugas():
    record = store().create_tugas(json_payload())
    return jsonify(record), 201


@api.get("/tugas/<int:item_id>")
def get_tugas(item_id):
    return jsonify(store().get_tugas(item_id))


@api.put("/tugas/<int:item_id>")
def update_tugas(item_id):
    return jsonify(store().update_tugas(item_id, json_payload()))


@api.delete("/tugas/<int:item_id>")
def delete_tugas(item_id):
    record = store().delete_tugas(item_id)
    return jsonify({"deleted": record["id"]})


@api.get("/rekap")
def rekap():
    return jsonify(store().rekap())


def cors_origins():
    raw = os.environ.get("CORS_ORIGINS", "")
    return {origin.strip().rstrip("/") for origin in raw.split(",") if origin.strip()}


def configure_logging():
    logger = logging.getLogger("studytask")
    if not logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
        logger.addHandler(handler)
        logger.propagate = False
    raw = (os.environ.get("LOG_LEVEL") or "INFO").strip().upper()
    level = logging.getLevelName(raw)
    if not isinstance(level, int):
        logger.warning("LOG_LEVEL=%s tidak dikenal. Memakai INFO.", raw)
        level = logging.INFO
    logger.setLevel(level)
    return logger


def create_app():
    logger = configure_logging()
    app = Flask(__name__, static_folder=str(FRONTEND), static_url_path="")
    app.json.ensure_ascii = False
    app.json.sort_keys = False
    app.config["APP_VERSION"] = os.environ.get("APP_VERSION", "1.0.0")
    app.config["ENVIRONMENT"] = os.environ.get("APP_ENV", "development")

    store_instance = Store()
    account_store = AccountStore()
    app.extensions["store"] = store_instance
    app.extensions["accounts"] = account_store
    app.extensions["sessions"] = {}
    app.register_blueprint(api)
    origins = cors_origins()

    @app.get("/")
    def index():
        return send_from_directory(str(FRONTEND), "index.html")

    @app.errorhandler(ApiError)
    def handle_api_error(error):
        payload = {"error": error.message}
        if error.code:
            payload["code"] = error.code
        if error.fields:
            payload["fields"] = error.fields
        return jsonify(payload), error.status

    @app.errorhandler(404)
    def not_found(_error):
        if request.path.startswith("/api/"):
            return jsonify({"error": "Endpoint tidak ditemukan."}), 404
        return jsonify({"error": "Halaman tidak ditemukan."}), 404

    @app.after_request
    def add_headers(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "same-origin"
        if request.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
            origin = (request.headers.get("Origin") or "").rstrip("/")
            if origin and origin in origins:
                response.headers["Access-Control-Allow-Origin"] = origin
                response.headers["Access-Control-Allow-Methods"] = (
                    "GET, POST, PUT, DELETE, OPTIONS"
                )
                response.headers["Access-Control-Allow-Headers"] = "Content-Type, Authorization"
                response.headers["Access-Control-Max-Age"] = "600"
                response.headers.add("Vary", "Origin")
            logger.info("%s %s %s", request.method, request.path, response.status_code)
        return response

    return app
