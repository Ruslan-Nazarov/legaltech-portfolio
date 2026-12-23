"""CLI entrypoint for GigaLegal_Demo_2026."""

from __future__ import annotations

import argparse
import threading
import time
import webbrowser

import uvicorn

from .db import DEFAULT_DB_PATH, init_db
from .server import create_app


def main() -> None:
    parser = argparse.ArgumentParser(description="GigaLegal_Demo_2026 synthetic showcase server")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=18890)
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument("--reset", action="store_true", help="Reset demo SQLite DB to initial synthetic state")
    args = parser.parse_args()

    init_db(DEFAULT_DB_PATH, force_reset=args.reset)
    app = create_app(DEFAULT_DB_PATH)
    url = f"http://{args.host}:{args.port}/"

    if not args.no_browser:
        def _open() -> None:
            time.sleep(0.8)
            webbrowser.open(url)
        threading.Thread(target=_open, daemon=True).start()

    print(f"GigaLegal_Demo_2026 running at {url}")
    uvicorn.run(app, host=args.host, port=args.port, log_level="warning")


if __name__ == "__main__":
    main()
