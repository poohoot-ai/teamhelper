"""DB 연결과 세션 (PostgreSQL 16 + pgvector)."""

from collections.abc import Iterator
from functools import lru_cache
from typing import Annotated

from fastapi import Depends
from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import DeclarativeBase, Session

from app.core.config import get_settings


class Base(DeclarativeBase):
    pass


@lru_cache
def get_engine() -> Engine:
    url = get_settings().database_url
    if url is None:
        raise RuntimeError("DATABASE_URL is not set")
    # hide_parameters: 오류 문구에 저장하려던 값(개인 기록)이 섞이지 않게 한다.
    return create_engine(
        url.get_secret_value(),
        pool_pre_ping=True,
        hide_parameters=True,
        connect_args={"connect_timeout": 3},
    )


def get_session() -> Iterator[Session]:
    """요청마다 세션 1개. 저장은 service에서 commit하고, 예외가 나면 되돌린다."""
    with Session(get_engine(), expire_on_commit=False) as session:
        yield session


SessionDep = Annotated[Session, Depends(get_session)]
