"""DB 테스트 준비.

TEST_DATABASE_URL에 pgvector가 있는 PostgreSQL 16 주소를 넣으면 DB 테스트도 실행한다.
그 서버에 임시 DB를 새로 만들어 쓰고 지우므로 기존 DB의 데이터는 건드리지 않는다.
예: postgresql+psycopg://crumbie:<비밀번호>@localhost:5432/crumbie
"""

import os
import uuid
from collections.abc import Callable, Iterator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import Engine, create_engine, text
from sqlalchemy.engine import make_url

from app.core.config import get_settings
from app.core.db import get_engine

BACKEND = Path(__file__).parents[1]


def _clear_caches() -> None:
    get_settings.cache_clear()
    get_engine.cache_clear()


@pytest.fixture(scope="session")
def new_database() -> Iterator[Callable[[], str]]:
    """부를 때마다 빈 임시 DB를 만들고 주소를 준다."""
    server = os.environ.get("TEST_DATABASE_URL")
    if not server:
        pytest.skip("TEST_DATABASE_URL이 없어 DB 테스트를 건너뜀")
    admin = create_engine(server, isolation_level="AUTOCOMMIT")
    names: list[str] = []

    def create() -> str:
        name = f"crumbie_test_{uuid.uuid4().hex}"
        with admin.connect() as connection:
            connection.execute(text(f'CREATE DATABASE "{name}"'))
        names.append(name)
        return make_url(server).set(database=name).render_as_string(hide_password=False)

    yield create
    with admin.connect() as connection:
        for name in names:
            connection.execute(text(f'DROP DATABASE "{name}" WITH (FORCE)'))
    admin.dispose()


@pytest.fixture(scope="session")
def run_alembic() -> Callable[[str, str, str], None]:
    def run(url: str, action: str, revision: str) -> None:
        with pytest.MonkeyPatch.context() as patch:
            patch.setenv("DATABASE_URL", url)
            _clear_caches()
            try:
                getattr(command, action)(Config(BACKEND / "alembic.ini"), revision)
            finally:
                get_engine().dispose()
                _clear_caches()

    return run


@pytest.fixture(scope="session")
def migrated_url(
    new_database: Callable[[], str], run_alembic: Callable[[str, str, str], None]
) -> str:
    url = new_database()
    run_alembic(url, "upgrade", "head")
    return url


@pytest.fixture
def engine(migrated_url: str) -> Iterator[Engine]:
    engine = create_engine(migrated_url)
    yield engine
    engine.dispose()
