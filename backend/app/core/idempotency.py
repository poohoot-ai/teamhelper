"""중복 저장 방지 (API 설계서 2.5, NFR-017).

1. 키를 먼저 저장하고 commit해서 동시에 들어온 같은 요청이 '처리 중'임을 알게 한다.
2. 기록과 응답을 한 트랜잭션으로 저장한다. 응답만 남거나 기록만 남는 일이 없다.
3. 실패하면 기록을 되돌리고 키를 지워 같은 키로 다시 시도할 수 있게 한다.
"""

import hashlib
import uuid
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Annotated, Any

from fastapi import Header
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from sqlalchemy import delete, func, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.core.errors import ApiError
from app.core.models import IdempotencyKey

KEEP_FOR = timedelta(hours=24)
# 서버가 처리 중에 꺼져도 이 시간이 지나면 같은 키로 다시 시도할 수 있다(메시지 처리 최대 30초).
IN_PROGRESS_FOR = timedelta(minutes=5)

IdempotencyKeyHeader = Annotated[
    uuid.UUID,
    Header(
        alias="Idempotency-Key", description="요청마다 새로 만든 UUID. 다시 시도할 때는 같은 값"
    ),
]


@dataclass(frozen=True)
class SavedResponse:
    status_code: int
    body: Any
    replayed: bool

    def to_response(self) -> JSONResponse:
        return JSONResponse(self.body, self.status_code)


def hash_request(method: str, path: str, *parts: bytes) -> str:
    """같은 요청인지 비교할 값. 파일이 있으면 파일 내용도 parts에 넣는다."""
    digest = hashlib.sha256()
    for part in (method.encode(), path.encode(), *parts):
        digest.update(len(part).to_bytes(8, "big"))
        digest.update(part)
    return digest.hexdigest()


def run_once(
    session: Session,
    user_id: uuid.UUID,
    key: uuid.UUID,
    request_hash: str,
    work: Callable[[Session], tuple[int, BaseModel]],
) -> SavedResponse:
    """work를 한 번만 실행한다. work 안에서는 commit하지 않는다."""
    claimed_at = _claim(session, user_id, key, request_hash)
    if claimed_at is None:
        return _replay(session, user_id, key, request_hash)

    mine = (
        IdempotencyKey.user_id == user_id,
        IdempotencyKey.idempotency_key == str(key),
        IdempotencyKey.created_at == claimed_at,
    )
    try:
        status_code, model = work(session)
        body = model.model_dump(mode="json")
        session.flush()
        saved = session.execute(
            update(IdempotencyKey)
            .where(*mine)
            .values(
                status_code=status_code,
                response_body=body,
                expires_at=func.clock_timestamp() + KEEP_FOR,
            )
            .returning(IdempotencyKey.user_id)
            .execution_options(synchronize_session=False)
        ).first()
        if saved is None:  # 너무 오래 걸려 다른 요청이 키를 가져갔다.
            raise ApiError("request_in_progress")
        session.commit()
    except BaseException:
        session.rollback()
        session.execute(
            delete(IdempotencyKey)
            .where(*mine, IdempotencyKey.status_code.is_(None))
            .execution_options(synchronize_session=False)
        )
        session.commit()
        raise
    return SavedResponse(status_code, body, replayed=False)


def _claim(
    session: Session, user_id: uuid.UUID, key: uuid.UUID, request_hash: str
) -> datetime | None:
    """키를 새로 잡으면 잡은 시각을, 이미 쓰는 키이면 None을 준다. 만료된 키는 다시 쓴다."""
    values = {
        "request_hash": request_hash,
        "status_code": None,
        "response_body": None,
        "created_at": func.clock_timestamp(),
        "expires_at": func.clock_timestamp() + IN_PROGRESS_FOR,
    }
    claimed_at = session.execute(
        insert(IdempotencyKey)
        .values(user_id=user_id, idempotency_key=str(key), **values)
        .on_conflict_do_update(
            constraint="pk_idempotency_keys",
            set_=values,
            where=IdempotencyKey.expires_at <= func.clock_timestamp(),
        )
        .returning(IdempotencyKey.created_at)
    ).scalar_one_or_none()
    session.commit()
    return claimed_at


def _replay(
    session: Session, user_id: uuid.UUID, key: uuid.UUID, request_hash: str
) -> SavedResponse:
    row = session.execute(
        select(
            IdempotencyKey.request_hash,
            IdempotencyKey.status_code,
            IdempotencyKey.response_body,
        ).where(IdempotencyKey.user_id == user_id, IdempotencyKey.idempotency_key == str(key))
    ).first()
    if row is None:  # 확인하는 사이에 처음 요청이 실패해 키가 지워졌다.
        raise ApiError("request_in_progress")
    if row.request_hash != request_hash:
        raise ApiError("idempotency_key_reused")
    if row.status_code is None:
        raise ApiError("request_in_progress")
    return SavedResponse(row.status_code, row.response_body, replayed=True)
