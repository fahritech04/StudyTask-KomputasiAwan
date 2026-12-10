"""Ambil tangkapan layar StudyTask lewat CDP (Edge/Chrome headless).

Dipakai untuk dokumentasi Tugas 10, 11, dan 12. Jalankan server lebih dulu:

    python run.py --port 5055
    python tools/capture.py --base http://127.0.0.1:5055 --out ../assets/studytask

Setiap adegan: buka halaman, jalankan JS persiapan (login, isi formulir),
tunggu, lalu simpan PNG.
"""

import argparse
import base64
import json
import os
import shutil
import socket
import subprocess
import tempfile
import time
import urllib.request
from pathlib import Path

import websocket

BROWSERS = [
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
]


def free_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def launch(port, width, height):
    exe = next((path for path in BROWSERS if Path(path).exists()), None)
    if not exe:
        raise SystemExit("Edge/Chrome tidak ditemukan.")
    profile = tempfile.mkdtemp(prefix="studytask-capture-")
    args = [
        exe,
        "--headless=new",
        "--disable-gpu",
        "--no-first-run",
        "--no-default-browser-check",
        "--hide-scrollbars",
        "--force-device-scale-factor=1",
        f"--remote-debugging-port={port}",
        f"--user-data-dir={profile}",
        f"--window-size={width},{height}",
        "about:blank",
    ]
    process = subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(60):
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/json/version", timeout=0.5):
                return process, profile
        except Exception:
            time.sleep(0.25)
    process.kill()
    raise SystemExit("Browser tidak siap.")


class Tab:
    def __init__(self, port):
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/json/list") as response:
            targets = json.load(response)
        page = next(item for item in targets if item["type"] == "page")
        self.ws = websocket.create_connection(page["webSocketDebuggerUrl"], timeout=30)
        self.counter = 0
        self.call("Page.enable")
        self.call("Runtime.enable")
        self.call("Emulation.setDeviceMetricsOverride", width=1440, height=1100, deviceScaleFactor=1, mobile=False)

    def call(self, method, **params):
        self.counter += 1
        payload = {"id": self.counter, "method": method, "params": params}
        self.ws.send(json.dumps(payload))
        while True:
            message = json.loads(self.ws.recv())
            if message.get("id") == self.counter:
                if "error" in message:
                    raise RuntimeError(f"{method}: {message['error']}")
                return message.get("result", {})

    def goto(self, url, wait=1.4):
        self.call("Page.navigate", url=url)
        time.sleep(wait)

    def eval(self, script, wait=0.0):
        result = self.call(
            "Runtime.evaluate",
            expression=script,
            awaitPromise=True,
            returnByValue=True,
        )
        if wait:
            time.sleep(wait)
        return result.get("result", {}).get("value")

    def metrics(self, width, height):
        self.call("Emulation.setDeviceMetricsOverride", width=width, height=height, deviceScaleFactor=1, mobile=False)
        time.sleep(0.3)

    def shot(self, path):
        result = self.call("Page.captureScreenshot", format="png", captureBeyondViewport=False)
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        Path(path).write_bytes(base64.b64decode(result["data"]))
        print(f"saved {path}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", default="http://127.0.0.1:5055")
    parser.add_argument("--out", default="../assets/studytask")
    parser.add_argument("--only", default="", help="Saring nama adegan (substring).")
    args = parser.parse_args()
    base = args.base.rstrip("/")
    out = Path(args.out).resolve()
    port = free_port()
    process, profile = launch(port, 1440, 1100)
    try:
        tab = Tab(port)
        run(tab, base, out, args.only)
    finally:
        process.kill()
        shutil.rmtree(profile, ignore_errors=True)


SCENES = []


def scene(name):
    def register(fn):
        SCENES.append((name, fn))
        return fn

    return register


def register_account(tab, base, email="ayayo@example.com", password="sandi-kelas-2026"):
    """Daftarkan akun demo lewat API. Aman dipanggil berulang (409 diabaikan)."""
    body = json.dumps({"nama": "Ayayo Team", "email": email, "password": password}).encode()
    request = urllib.request.Request(
        f"{base}/api/auth/register",
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            return json.load(response)["token"]
    except urllib.error.HTTPError as error:
        if error.code != 409:
            raise
    login = urllib.request.Request(
        f"{base}/api/auth/login",
        data=json.dumps({"email": email, "password": password}).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(login, timeout=10) as response:
        return json.load(response)["token"]


@scene("t10-wireframe-login")
def _(tab, base, out):
    tab.metrics(1440, 1100)
    tab.goto(f"{base}/#/login")
    tab.eval("localStorage.clear(); location.hash = '#/login';")
    time.sleep(0.6)
    tab.shot(out / "t10-wireframe-login.png")


@scene("t10-wireframe-register")
def _(tab, base, out):
    tab.goto(f"{base}/#/register")
    time.sleep(0.8)
    tab.shot(out / "t10-wireframe-register.png")


@scene("t10-wireframe-dashboard")
def _(tab, base, out):
    token = register_account(tab, base)
    tab.goto(f"{base}/")
    tab.eval(
        f"localStorage.setItem('studytask-token', '{token}');"
        "localStorage.setItem('studytask-theme', 'light');"
        "location.reload();",
        wait=2.8,
    )
    tab.eval("location.hash = '#/dashboard';")
    time.sleep(1.0)
    tab.shot(out / "t10-wireframe-dashboard.png")


@scene("t10-wireframe-tugas")
def _(tab, base, out):
    tab.eval("location.hash = '#/tugas';")
    time.sleep(0.9)
    tab.shot(out / "t10-wireframe-tugas.png")


@scene("t11-hifi-dashboard")
def _(tab, base, out):
    tab.metrics(1440, 1160)
    tab.eval("location.hash = '#/dashboard';")
    time.sleep(0.9)
    tab.shot(out / "t11-hifi-dashboard.png")


@scene("t11-hifi-tugas")
def _(tab, base, out):
    tab.eval("location.hash = '#/tugas';")
    time.sleep(0.9)
    tab.shot(out / "t11-hifi-tugas.png")


@scene("t11-hifi-rekap")
def _(tab, base, out):
    tab.eval("location.hash = '#/rekap';")
    time.sleep(0.9)
    tab.shot(out / "t11-hifi-rekap.png")


@scene("t11-hifi-mahasiswa")
def _(tab, base, out):
    tab.eval("location.hash = '#/mahasiswa';")
    time.sleep(0.8)
    tab.shot(out / "t11-hifi-mahasiswa.png")


@scene("t11-hifi-mata-kuliah")
def _(tab, base, out):
    tab.eval("location.hash = '#/mata-kuliah';")
    time.sleep(0.8)
    tab.shot(out / "t11-hifi-mata-kuliah.png")


@scene("t11-hifi-dialog-tugas")
def _(tab, base, out):
    tab.eval("location.hash = '#/tugas';")
    time.sleep(0.6)
    tab.eval("document.querySelector('[data-action=\"new-tugas\"]').click();")
    time.sleep(0.7)
    tab.shot(out / "t11-hifi-dialog-tugas.png")
    tab.eval("document.getElementById('dialog-tugas').close();")


@scene("t11-hifi-dark")
def _(tab, base, out):
    tab.eval("document.documentElement.dataset.theme = 'dark';")
    tab.eval("location.hash = '#/dashboard';")
    time.sleep(0.9)
    tab.shot(out / "t11-hifi-dashboard-dark.png")
    tab.eval("document.documentElement.dataset.theme = 'light';")


@scene("t11-hifi-mobile")
def _(tab, base, out):
    tab.metrics(420, 900)
    tab.eval("location.hash = '#/tugas';")
    time.sleep(1.0)
    tab.shot(out / "t11-hifi-mobile-tugas.png")
    tab.metrics(1440, 1160)


@scene("t12-profil")
def _(tab, base, out):
    tab.metrics(1440, 1400)
    tab.goto(f"{base}/profil.html", wait=1.4)
    tab.shot(out / "t12-profil-anggota.png")
    tab.metrics(1440, 1160)


@scene("t12-demo-vercel")
def _(tab, base, out):
    """Simulasi kondisi Vercel: API tidak tersedia, frontend memakai data/demo.json."""
    tab.metrics(1440, 1160)
    tab.goto(f"{base}/?demo=1")
    tab.eval("localStorage.clear(); localStorage.setItem('studytask-theme','light'); location.reload();", wait=2.8)
    tab.eval("location.hash = '#/dashboard';")
    time.sleep(0.8)
    tab.shot(out / "t12-demo-dashboard.png")
    tab.eval("location.hash = '#/tugas';")
    time.sleep(0.8)
    tab.shot(out / "t12-demo-tugas.png")


def run(tab, base, out, only):
    for name, fn in SCENES:
        if only and only not in name:
            continue
        fn(tab, base, out)
        tab.eval("document.activeElement && document.activeElement.blur();")


if __name__ == "__main__":
    main()
