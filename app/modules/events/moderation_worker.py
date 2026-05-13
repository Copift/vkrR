from __future__ import annotations

import threading
import time

from app.core.config import settings
from app.db.session import SessionLocal
from app.modules.events import service

_worker_thread: threading.Thread | None = None
_stop_event = threading.Event()


def _worker_loop() -> None:
    poll_seconds = max(1, int(settings.MODERATION_POLL_SECONDS or 1))
    while not _stop_event.is_set():
        db = SessionLocal()
        try:
            service.run_auto_moderation_batch(db)
        except Exception as exc:
            print(f"[moderation-worker] error: {exc}")
        finally:
            db.close()
        _stop_event.wait(poll_seconds)


def start_moderation_worker() -> None:
    global _worker_thread
    if _worker_thread and _worker_thread.is_alive():
        return
    _stop_event.clear()
    _worker_thread = threading.Thread(
        target=_worker_loop,
        name="moderation-worker",
        daemon=True,
    )
    _worker_thread.start()


def stop_moderation_worker() -> None:
    _stop_event.set()
