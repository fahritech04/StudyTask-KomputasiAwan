from pathlib import Path

from flask import Blueprint, Flask, current_app, jsonify, request, send_from_directory

from .errors import ApiError
from .store import STATUSES, Store

FRONTEND = Path(__file__).resolve().parent.parent / "frontend"

api = Blueprint("api", __name__, url_prefix="/api")


def store():
    return current_app.extensions["store"]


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


@api.get("/health")
def health():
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


def create_app():
    app = Flask(__name__, static_folder=str(FRONTEND), static_url_path="")
    app.json.ensure_ascii = False
    app.json.sort_keys = False
    app.extensions["store"] = Store()
    app.register_blueprint(api)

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
        return response

    return app
