"""Export the seed data as a static JSON snapshot for the Vercel deployment.

Vercel only hosts the static frontend, so the deployed page can render a
read-only demo of the same seed data. Run from the repository root:

    python tools/export_demo.py
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from backend.store import Store  # noqa: E402


def main():
    store = Store()
    snapshot = {
        "mahasiswa": store.list_mahasiswa(),
        "mata_kuliah": store.list_mata_kuliah(),
        "tugas": store.list_tugas(),
        "rekap": store.rekap(),
    }
    target = ROOT / "frontend" / "data" / "demo.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        json.dumps(snapshot, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"wrote {target.relative_to(ROOT)} ({target.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
