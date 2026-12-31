"""백그라운드 작업자. 서버와 함께 켜지며, 작업은 DB에 있으므로 꺼졌다 켜져도 이어서 한다."""

import logging
import threading
from collections.abc import Mapping
from datetime import UTC, datetime

from sqlalchemy import Engine

from app.ai.provider import get_ai_services
from app.core.db import get_engine
from app.core.jobs import FILE_DELETE, JobContext, JobHandler, run_next
from app.core.storage import get_storage
from app.feed.review import PHOTO_GROUP, PHOTO_REVIEW
from app.feed.uploads import delete_expired
from app.health import documents

logger = logging.getLogger("crumbie.jobs")

HANDLERS: Mapping[str, JobHandler] = {
    "file_delete": FILE_DELETE,
    "photo_review": PHOTO_REVIEW,
    "photo_group": PHOTO_GROUP,
    documents.JOB_TYPE: documents.MEDICAL_DOCUMENT,
}
POLL_SECONDS = 1.0
ERROR_WAIT_SECONDS = 30.0
CLEANUP_SECONDS = 600.0


def default_context() -> JobContext:
    return JobContext(ai=get_ai_services(), storage=get_storage())


def run_pending(engine: Engine, context: JobContext | None = None) -> int:
    """지금 할 수 있는 작업을 모두 처리하고 개수를 준다."""
    context, count = context or default_context(), 0
    while run_next(engine, HANDLERS, context):
        count += 1
    return count


class Worker:
    def __init__(self, threads: int) -> None:
        self._stop = threading.Event()
        self._threads = [
            threading.Thread(target=self._work, name=f"job-{index}", daemon=True)
            for index in range(threads)
        ]
        self._threads.append(threading.Thread(target=self._clean, name="cleanup", daemon=True))

    def start(self) -> None:
        for thread in self._threads:
            thread.start()

    def stop(self) -> None:
        self._stop.set()
        for thread in self._threads:
            thread.join(timeout=5)

    def _work(self) -> None:
        wait = 0.0
        while not self._stop.wait(wait):
            try:
                wait = 0.0 if run_next(get_engine(), HANDLERS, default_context()) else POLL_SECONDS
            except Exception as exc:  # DB가 꺼졌거나 아직 테이블이 없다. 잠시 뒤 다시 본다.
                logger.error("job worker error: %s", type(exc).__name__)
                wait = ERROR_WAIT_SECONDS

    def _clean(self) -> None:
        while not self._stop.wait(CLEANUP_SECONDS):
            try:
                # DB에 경로가 없는 임시 파일도 지운다. DB가 꺼져 있어도 지우도록 먼저 한다.
                get_storage().delete_temp_before(datetime.now(UTC) - documents.KEEP_FOR)
                delete_expired(get_engine())
                documents.expire(get_engine(), get_storage())
            except Exception as exc:
                logger.error("cleanup error: %s", type(exc).__name__)
