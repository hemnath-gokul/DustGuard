"""Run only as a local subprocess. Never use a live data directory."""

import os
import tempfile
import threading
from pathlib import Path


def run():
    with tempfile.TemporaryDirectory(prefix="dg-browser-") as folder:
        os.environ.update(
            DG_MODE="demo",
            DATABASE_URL="sqlite:///" + (Path(folder) / "ui.db").as_posix(),
            DG_SECURE_COOKIE="0",
        )
        import uvicorn

        from backend.manage import init
        from backend.worker import sync

        init()
        stop = threading.Event()

        def cycle():
            while not stop.wait(0.35):
                sync()

        runner = threading.Thread(target=cycle, daemon=True)
        runner.start()
        try:
            uvicorn.run("backend.main:app", host="127.0.0.1", port=18763, access_log=False)
        finally:
            stop.set()
            runner.join()


if __name__ == "__main__":
    run()
