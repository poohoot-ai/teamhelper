"""실제 PostgreSQL에서 마이그레이션, 모델, 중복 저장 방지를 확인한다."""

import uuid
from collections.abc import Callable
from datetime import timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pydantic import BaseModel
from sqlalchemy import Engine, create_engine, func, select, text, update
from sqlalchemy.orm import Session

from app.auth.models import User
from app.core import health
from app.core.errors import ApiError
from app.core.idempotency import hash_request, run_once
from app.core.ids import uuid7
from app.core.models import IdempotencyKey
from app.main import app
from app.models import Base

CATALOG = {
    "columns": """
        SELECT table_schema, table_name, column_name, udt_name, is_nullable, column_default,
               character_maximum_length, numeric_precision, numeric_scale,
               -- 마이그레이션이 지운 열은 번호를 비워 두므로 번호 대신 순서를 비교한다.
               row_number() OVER (PARTITION BY table_schema, table_name ORDER BY ordinal_position)
        FROM information_schema.columns
        WHERE table_schema IN ('public', 'knowledge') AND table_name <> 'alembic_version'""",
    "vector": """
        SELECT attname, format_type(atttypid, atttypmod) FROM pg_attribute
        WHERE attrelid = 'knowledge.knowledge_chunks'::regclass AND attnum > 0""",
    "constraints": """
        SELECT conrelid::regclass::text, conname, pg_get_constraintdef(oid) FROM pg_constraint
        WHERE connamespace IN ('public'::regnamespace, 'knowledge'::regnamespace)
          AND conname <> 'alembic_version_pkc'""",
    "indexes": """
        SELECT schemaname, tablename, indexname, indexdef FROM pg_indexes
        WHERE schemaname IN ('public', 'knowledge') AND tablename <> 'alembic_version'""",
}
DESIGN_SQL = Path(__file__).parents[2] / "docs/design/crumbie_schema_v1.5.sql"
TRIGGERS = "SELECT count(*) FROM pg_trigger WHERE NOT tgisinternal"


def _catalog(url: str) -> dict[str, set[tuple]]:
    engine = create_engine(url)
    with engine.connect() as connection:
        found = {
            name: {tuple(row) for row in connection.execute(text(sql))}
            for name, sql in CATALOG.items()
        }
    engine.dispose()
    return found


def test_upgrade_downgrade_upgrade(
    new_database: Callable[[], str], run_alembic: Callable[[str, str, str], None]
):
    url = new_database()
    engine = create_engine(url)
    count = text(
        "SELECT count(*) FROM information_schema.tables"
        " WHERE table_schema IN ('public', 'knowledge') AND table_name <> 'alembic_version'"
    )
    for action, revision, tables, triggers in [
        ("upgrade", "head", 32, 22),
        ("downgrade", "base", 0, 0),
        ("upgrade", "head", 32, 22),
    ]:
        run_alembic(url, action, revision)
        with engine.connect() as connection:
            assert connection.scalar(count) == tables
            assert connection.scalar(text(TRIGGERS)) == triggers
    engine.dispose()


def test_removing_unused_columns_keeps_weights(
    new_database: Callable[[], str], run_alembic: Callable[[str, str, str], None]
):
    """기존 기록이 있는 DB에서 0003을 적용하고 되돌려도 남은 몸무게 값이 그대로이다."""
    url, ids = new_database(), {name: uuid7() for name in ("user", "pet", "talk", "message", "id")}
    run_alembic(url, "upgrade", "0002")
    before = _catalog(url)
    engine = create_engine(url)
    with engine.begin() as connection:
        for sql in (
            "INSERT INTO users (id) VALUES (:user)",
            "INSERT INTO pets (id, user_id, name, species, age_value, age_unit, age_reference_date)"
            " VALUES (:pet, :user, '초코', 'dog', 3, 'year', '2026-12-01')",
            "INSERT INTO conversations (id, user_id, pet_id) VALUES (:talk, :user, :pet)",
            "INSERT INTO messages (id, conversation_id, role, content, input_source)"
            " VALUES (:message, :talk, 'user', '4.5kg', 'text')",
            "INSERT INTO weight_measurements (id, user_id, pet_id, created_by, measured_on,"
            " weight_kg, source, raw_text, source_message_id)"
            " VALUES (:id, :user, :pet, :user, '2026-12-01', 4.5, 'chat', '4.5kg', :message)",
            "INSERT INTO guidance_events (id, user_id, pet_id, event_type, evidence_status,"
            " message_id, dedupe_key)"
            " VALUES (:id, :user, :pet, 'food_warning', 'found', :message, 'food:포도')",
        ):
            connection.execute(text(sql), ids)

    kept = text(
        "SELECT id, user_id, pet_id, created_by, measured_on, weight_kg, source,"
        " medical_visit_id, created_at, updated_at FROM weight_measurements"
    )
    with engine.connect() as connection:
        rows = connection.execute(kept).all()
    assert len(rows) == 1
    for action, revision in (("upgrade", "0003"), ("downgrade", "0002"), ("upgrade", "0003")):
        run_alembic(url, action, revision)
        with engine.connect() as connection:
            assert connection.execute(kept).all() == rows
        if action == "downgrade":
            restored = _catalog(url)
            # 되살린 컬럼은 맨 뒤에 붙으므로 순서(마지막 값)는 비교하지 않는다.
            assert {row[:-1] for row in restored["columns"]} == {
                row[:-1] for row in before["columns"]
            }
            assert restored["constraints"] == before["constraints"]
            assert restored["indexes"] == before["indexes"]
    engine.dispose()


def test_models_match_migration(new_database: Callable[[], str], migrated_url: str):
    url = new_database()
    engine = create_engine(url)
    with engine.begin() as connection:
        connection.execute(text("CREATE EXTENSION vector"))
        connection.execute(text("CREATE SCHEMA knowledge"))
        Base.metadata.create_all(connection)
    engine.dispose()
    models, migration = _catalog(url), _catalog(migrated_url)
    for name in CATALOG:
        assert models[name] == migration[name], name


def test_migration_matches_design_sql(new_database: Callable[[], str], migrated_url: str):
    """마이그레이션을 모두 적용한 DB가 설계 SQL(docs/design)로 만든 DB와 같다."""
    if not DESIGN_SQL.exists():
        pytest.skip("설계 SQL 파일이 없음")
    url = new_database()
    engine = create_engine(url)
    raw = engine.raw_connection()
    raw.driver_connection.execute(DESIGN_SQL.read_text(encoding="utf-8"))
    raw.commit()
    raw.close()
    engine.dispose()
    design, migration = _catalog(url), _catalog(migrated_url)
    for name in CATALOG:
        assert design[name] == migration[name], name


def test_updated_at_changes(engine: Engine):
    with Session(engine) as session:
        user = User()
        session.add(user)
        session.commit()
        before = user.updated_at
        user.status = "deleting"
        session.commit()
        assert user.updated_at > before


class Saved(BaseModel):
    count: int


@pytest.fixture
def user_id(engine: Engine) -> uuid.UUID:
    with Session(engine) as session:
        user = User()
        session.add(user)
        session.commit()
        return user.id


def _add_user(session: Session) -> tuple[int, Saved]:
    session.add(User())
    return 201, Saved(count=1)


def _users(engine: Engine) -> int:
    with Session(engine) as session:
        return session.scalar(select(func.count()).select_from(User)) or 0


def test_same_request_is_saved_once(engine: Engine, user_id: uuid.UUID):
    key, request_hash, before = uuid7(), hash_request("POST", "/x", b"1"), _users(engine)
    with Session(engine) as session:
        first = run_once(session, user_id, key, request_hash, _add_user)
        second = run_once(session, user_id, key, request_hash, _add_user)
        with pytest.raises(ApiError) as reused:
            run_once(session, user_id, key, hash_request("POST", "/x", b"2"), _add_user)
    assert (first.status_code, first.body, first.replayed) == (201, {"count": 1}, False)
    assert (second.status_code, second.body, second.replayed) == (201, {"count": 1}, True)
    assert reused.value.code == "idempotency_key_reused"
    assert _users(engine) == before + 1


def test_failed_request_can_be_retried(engine: Engine, user_id: uuid.UUID):
    key, request_hash, before = uuid7(), hash_request("POST", "/x"), _users(engine)

    def fail(session: Session) -> tuple[int, Saved]:
        _add_user(session)
        session.flush()
        raise ApiError("ai_unavailable")

    with Session(engine) as session:
        with pytest.raises(ApiError):
            run_once(session, user_id, key, request_hash, fail)
        assert _users(engine) == before
        assert not run_once(session, user_id, key, request_hash, _add_user).replayed
    assert _users(engine) == before + 1


def test_same_request_in_progress(engine: Engine, user_id: uuid.UUID):
    key, request_hash = uuid7(), hash_request("POST", "/x")
    codes: list[str] = []

    def work(session: Session) -> tuple[int, Saved]:
        with Session(engine) as other, pytest.raises(ApiError) as error:
            run_once(other, user_id, key, request_hash, _add_user)
        codes.append(error.value.code)
        return _add_user(session)

    with Session(engine) as session:
        assert run_once(session, user_id, key, request_hash, work).status_code == 201
    assert codes == ["request_in_progress"]


def test_request_that_lost_its_key_saves_nothing(engine: Engine, user_id: uuid.UUID):
    """처리가 너무 길어져 키가 만료되고 재시도가 먼저 끝나면, 늦은 쪽은 저장하지 않는다."""
    key, request_hash, before = uuid7(), hash_request("POST", "/x"), _users(engine)

    def slow(session: Session) -> tuple[int, Saved]:
        with Session(engine) as other:
            other.execute(
                update(IdempotencyKey)
                .where(IdempotencyKey.idempotency_key == str(key))
                .values(expires_at=func.now() - timedelta(minutes=1))
            )
            other.commit()
            run_once(other, user_id, key, request_hash, _add_user)
        return _add_user(session)

    with Session(engine) as session:
        with pytest.raises(ApiError) as error:
            run_once(session, user_id, key, request_hash, slow)
        assert error.value.code == "request_in_progress"
        assert run_once(session, user_id, key, request_hash, _add_user).replayed
    assert _users(engine) == before + 1


def test_ready_with_real_database(engine: Engine, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(health, "get_engine", lambda: engine)
    assert TestClient(app).get("/health/ready").json()["checks"]["database"] == "ok"
