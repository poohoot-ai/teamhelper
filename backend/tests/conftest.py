"""DB 테스트 준비.

TEST_DATABASE_URL에 pgvector가 있는 PostgreSQL 16 주소를 넣으면 DB 테스트도 실행한다.
그 서버에 임시 DB를 새로 만들어 쓰고 지우므로 기존 DB의 데이터는 건드리지 않는다.
예: postgresql+psycopg://crumbie:<비밀번호>@localhost:5432/crumbie
"""

import os
import uuid
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from httpx import Response
from sqlalchemy import Engine, create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.db import get_engine, get_session
from app.core.ids import uuid7
from app.core.storage import LocalStorage, get_storage
from app.main import app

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


@pytest.fixture
def db(engine: Engine) -> Iterator[Session]:
    with Session(engine) as session:
        yield session


@pytest.fixture
def settings_env(monkeypatch: pytest.MonkeyPatch) -> Iterator[pytest.MonkeyPatch]:
    """환경변수를 바꾼 뒤 get_settings.cache_clear()를 부르면 새 설정이 적용된다."""
    monkeypatch.setenv("AUTH_SECRET", "test-secret-" + "x" * 32)
    get_settings.cache_clear()
    yield monkeypatch
    monkeypatch.undo()
    get_settings.cache_clear()


@pytest.fixture
def storage(tmp_path: Path) -> LocalStorage:
    return LocalStorage(tmp_path / "files")


@pytest.fixture
def browser(
    engine: Engine, settings_env: pytest.MonkeyPatch, storage: LocalStorage
) -> Iterator[Callable[[], TestClient]]:
    """로그인하지 않은 새 브라우저를 만든다. 쿠키가 Secure라서 https 주소를 쓴다."""

    def override() -> Iterator[Session]:
        with Session(engine, expire_on_commit=False) as session:
            yield session

    app.dependency_overrides[get_session] = override
    app.dependency_overrides[get_storage] = lambda: storage
    yield lambda: TestClient(app, base_url="https://testserver", follow_redirects=False)
    app.dependency_overrides.clear()


@dataclass
class Member:
    """로그인한 회원의 브라우저. 화면처럼 CSRF 헤더와 Idempotency-Key를 붙여 보낸다."""

    client: TestClient
    pet_id: str = ""

    def get(self, path: str, **params: Any) -> Response:
        return self.client.get(f"/api/v1{path}", params=params)

    def send(
        self, method: str, path: str, *, key: uuid.UUID | None = None, **request: Any
    ) -> Response:
        headers = {
            "X-CSRF-Token": self.client.cookies["csrf_token"],
            "Idempotency-Key": str(key or uuid7()),
        }
        return self.client.request(method, f"/api/v1{path}", headers=headers, **request)

    def post(self, path: str, json: Any = None, key: uuid.UUID | None = None) -> Response:
        return self.send("POST", path, key=key, json=json)

    def talk(self) -> str:
        return self.post("/conversations").json()["id"]

    def say(self, talk: str, content: str, key: uuid.UUID | None = None) -> dict[str, Any]:
        body = {"content": content, "input_source": "text"}
        response = self.post(f"/conversations/{talk}/messages", body, key)
        assert response.status_code == 200, response.text
        return response.json()


PET = {"name": "초코", "species": "dog", "age_value": 3, "age_unit": "year"}


@pytest.fixture
def new_member(
    browser: Callable[[], TestClient], settings_env: pytest.MonkeyPatch
) -> Callable[..., Member]:
    settings_env.setenv("DEV_LOGIN_ENABLED", "true")
    get_settings.cache_clear()

    def create(*, with_pet: bool = True) -> Member:
        client = browser()
        name = f"t-{uuid.uuid4().hex[:20]}"
        assert client.post("/api/v1/auth/dev-login", json={"name": name}).status_code == 204
        member = Member(client)
        if with_pet:
            member.pet_id = member.post("/pets", PET).json()["id"]
        return member

    return create


@pytest.fixture
def member(new_member: Callable[..., Member]) -> Member:
    return new_member()
