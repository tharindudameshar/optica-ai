#!/usr/bin/env python3
"""Optica Studio native Mac window — local server + pywebview (OpticMask-style)."""

from __future__ import annotations

import os
import socket
import sys
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

HOST = "127.0.0.1"
PORT = 8765


def _prepare_frozen() -> None:
    cache = Path.home() / "Library" / "Caches" / "OpticaStudio"
    (cache / "mpl").mkdir(parents=True, exist_ok=True)
    os.environ.setdefault("MPLCONFIGDIR", str(cache / "mpl"))
    os.environ.setdefault("PYTHONDONTWRITEBYTECODE", "1")
    os.environ.setdefault("PYWEBVIEW_GUI", "cocoa")
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        root = Path(sys._MEIPASS)
        os.chdir(root)
        if str(root) not in sys.path:
            sys.path.insert(0, str(root))
    else:
        root = Path(__file__).resolve().parents[2]
        os.chdir(root)
        if str(root) not in sys.path:
            sys.path.insert(0, str(root))


def _free_port(preferred: int) -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        try:
            sock.bind((HOST, preferred))
            return preferred
        except OSError:
            sock.bind((HOST, 0))
            return int(sock.getsockname()[1])


def _wait_ready(base: str, timeout: float = 90.0) -> None:
    deadline = time.time() + timeout
    url = f"{base}/api/health"
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=1.0) as resp:
                if resp.status == 200:
                    return
        except (urllib.error.URLError, TimeoutError, ConnectionError, OSError):
            time.sleep(0.2)
    raise RuntimeError(f"Optica Studio server did not start: {url}")


def main() -> None:
    _prepare_frozen()
    import uvicorn
    import webview

    from apps.studio.api import app

    port = _free_port(PORT)
    base = f"http://{HOST}:{port}"

    def run_server() -> None:
        uvicorn.run(app, host=HOST, port=port, log_level="warning", access_log=False)

    threading.Thread(target=run_server, daemon=True).start()
    _wait_ready(base)

    webview.create_window(
        title="Optica Studio",
        url=base,
        width=1440,
        height=920,
        min_size=(960, 640),
        background_color="#1e1e1e",
    )
    # Force native WKWebView — never fall back to the system browser
    webview.start(gui="cocoa")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        log = Path.home() / "Library" / "Logs" / "OpticaStudio.log"
        log.parent.mkdir(parents=True, exist_ok=True)
        log.write_text(f"{type(exc).__name__}: {exc}\n", encoding="utf-8")
        raise
