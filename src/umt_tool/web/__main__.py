"""Launcher entrypoint for `python -m src.umt_tool.web`."""

from __future__ import annotations

import argparse
import os
import socket
import threading
import time
import webbrowser

import uvicorn


def _is_port_open(host: str, port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(0.5)
        return sock.connect_ex((host, port)) == 0


def _open_when_ready(host: str, port: int, url: str) -> None:
    deadline = time.monotonic() + 20.0
    while time.monotonic() < deadline:
        if _is_port_open(host, port):
            webbrowser.open(url)
            return
        time.sleep(0.25)


def main() -> None:
    parser = argparse.ArgumentParser(description="Start UMT Admission Web UI")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=int(os.environ.get("UMT_PORT", "8765")))
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()

    url = f"http://{args.host}:{args.port}"
    if _is_port_open(args.host, args.port):
        print(f"[UMT Tool] Server da chay san tai {url}. Dang mo trinh duyet...")
        if not args.no_browser:
            webbrowser.open(url)
        return

    if not args.no_browser:
        threading.Thread(
            target=_open_when_ready,
            args=(args.host, args.port, url),
            daemon=True,
        ).start()

    uvicorn.run("src.umt_tool.web.app:app", host=args.host, port=args.port)


if __name__ == "__main__":
    main()
