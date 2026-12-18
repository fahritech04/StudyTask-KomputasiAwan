import argparse
import os
from pathlib import Path


def load_env_file():
    """Baca .env sederhana (KEY=VALUE) sebelum aplikasi dibuat.

    Nilai yang sudah ada di environment tidak ditimpa, sehingga
    EnvironmentFile dari systemd tetap menjadi sumber utama di server.
    """
    path = Path(__file__).resolve().parent / ".env"
    if not path.exists():
        return
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, val = line.partition("=")
        os.environ.setdefault(key.strip(), val.strip().strip('"').strip("'"))


load_env_file()

from backend.app import create_app  # noqa: E402  (harus setelah .env dimuat)

app = create_app()


def env_int(name, default):
    """Ambil bilangan bulat dari environment, berhenti dengan pesan jelas bila salah."""
    raw = (os.environ.get(name) or "").strip()
    if not raw:
        return default
    try:
        return int(raw)
    except ValueError:
        raise SystemExit(f"{name}={raw!r} bukan bilangan bulat. Perbaiki .env atau environment.")


def main():
    parser = argparse.ArgumentParser(description="Jalankan server StudyTask.")
    parser.add_argument(
        "--host",
        default=(os.environ.get("HOST") or "127.0.0.1").strip(),
        help="Alamat bind (default: HOST atau 127.0.0.1). Gunakan 0.0.0.0 untuk LAN/EC2.",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=env_int("PORT", 5000),
        help="Port HTTP (default: PORT atau 5000).",
    )
    args = parser.parse_args()
    app.run(host=args.host, port=args.port, debug=False, threaded=True)


if __name__ == "__main__":
    main()
