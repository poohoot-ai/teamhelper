"""백그라운드 작업 대기열 (DB 설계서 5.7.4 jobs).

작업은 기록과 같은 트랜잭션에서 넣는다. 작업자는 하나를 가져와 잠그고(commit) 처리한 뒤,
결과와 '성공'을 한 트랜잭션으로 저장한다. 실패하면 정해진 횟수만 다시 시도한다.
"""

import json
import logging
import uuid
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import Engine, and_, or_, select, update
from sqlalchemy.orm import Session

from app.ai.errors import AiTimeoutError, AiUnavailableError
from app.ai.interfaces import AiServices
from app.core.models import Job
from app.core.storage import FileStorage

logger = logging.getLogger("crumbie.jobs")

LOCK_FOR = timedelta(minutes=2)
RETRY_AFTER = timedelta(seconds=3)


@dataclass(frozen=True)
class JobContext:
    ai: AiServices
    storage: FileStorage


@dataclass(frozen=True)
class JobHandler:
    # 여러 번 실행해도 결과가 같아야 한다. 안에서 commit하지 않는다.
    run: Callable[[Session, dict[str, Any], JobContext], None]
    # 마지막 시도까지 실패했을 때 상태를 정리한다.
    give_up: Callable[[Session, dict[str, Any]], None] | None = None


def enqueue(
    session: Session, job_type: str, payload: dict[str, Any], user_id: uuid.UUID | None = None
) -> None:
    """payload에는 대상의 ID나 파일 경로만 넣는다. 기록 내용은 넣지 않는다."""
    session.add(Job(job_type=job_type, payload=payload, subject_user_id=user_id))
    session.flush()


@dataclass(frozen=True)
class _Claimed:
    id: uuid.UUID
    job_type: str
    payload: dict[str, Any]
    locked_until: datetime
    is_last_try: bool
    is_exhausted: bool


def _claim(session: Session, job_types: list[str]) -> _Claimed | None:
    now = datetime.now(UTC)
    job = session.scalar(
        select(Job)
        .where(
            Job.job_type.in_(job_types),
            or_(
                and_(Job.status == "queued", Job.run_after <= now),
                # 처리하던 서버가 꺼져 잠금 시간이 지난 작업
                and_(Job.status == "running", Job.locked_until <= now),
            ),
        )
        .order_by(Job.run_after, Job.id)
        .limit(1)
        .with_for_update(skip_locked=True)
    )
    if job is None:
        session.rollback()
        return None
    exhausted = job.attempts >= job.max_attempts
    job.status = "running"
    job.locked_until = now + LOCK_FOR
    if not exhausted:
        job.attempts += 1
    claimed = _Claimed(
        id=job.id,
        job_type=job.job_type,
        payload=job.payload,
        locked_until=job.locked_until,
        is_last_try=job.attempts >= job.max_attempts,
        is_exhausted=exhausted,
    )
    session.commit()
    return claimed


def _finish(session: Session, claimed: _Claimed, **values: Any) -> bool:
    """내가 잠근 작업일 때만 상태를 바꾼다. 늦게 끝난 작업자가 결과를 덮어쓰지 못한다."""
    changed = session.execute(
        update(Job)
        .where(Job.id == claimed.id, Job.locked_until == claimed.locked_until)
        .values(locked_until=None, **values)
        .returning(Job.id)
        .execution_options(synchronize_session=False)
    ).first()
    return changed is not None


def _error_code(error: Exception | None) -> str:
    if isinstance(error, AiTimeoutError):
        return "ai_timeout"
    if isinstance(error, AiUnavailableError):
        return "ai_unavailable"
    return "internal_error" if error else "interrupted"


def run_next(engine: Engine, handlers: Mapping[str, JobHandler], context: JobContext) -> bool:
    """작업 하나를 처리한다. 할 일이 없으면 False를 준다."""
    with Session(engine, expire_on_commit=False) as session:
        claimed = _claim(session, list(handlers))
        if claimed is None:
            return False
        handler, error = handlers[claimed.job_type], None
        if not claimed.is_exhausted:
            try:
                handler.run(session, claimed.payload, context)
                if _finish(session, claimed, status="succeeded", error_code=None):
                    session.commit()
                else:
                    session.rollback()
                return True
            except Exception as exc:
                session.rollback()
                error = exc

        code = _error_code(error)
        # 예외 문구에는 기록 내용이 섞일 수 있어 종류만 남긴다.
        logger.warning(
            json.dumps(
                {
                    "job_id": str(claimed.id),
                    "job_type": claimed.job_type,
                    "error": type(error).__name__ if error else code,
                    "final": claimed.is_last_try,
                }
            )
        )
        if claimed.is_last_try:
            if handler.give_up:
                handler.give_up(session, claimed.payload)
            done = _finish(session, claimed, status="failed", error_code=code)
        else:
            retry_at = datetime.now(UTC) + RETRY_AFTER
            done = _finish(session, claimed, status="queued", error_code=code, run_after=retry_at)
        if done:
            session.commit()
        else:
            session.rollback()
        return True


# --- 파일 삭제 ---


def enqueue_file_delete(session: Session, keys: list[str], user_id: uuid.UUID) -> None:
    """행을 지우는 트랜잭션에서 부른다. commit된 뒤에만 파일이 지워진다."""
    if keys:
        enqueue(session, "file_delete", {"keys": keys}, user_id)


def _delete_files(session: Session, payload: dict[str, Any], context: JobContext) -> None:
    for key in payload["keys"]:
        context.storage.delete(key)


FILE_DELETE = JobHandler(run=_delete_files)
