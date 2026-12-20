"""Alembic 실행 환경. 접속 주소는 앱과 같은 DATABASE_URL을 쓴다."""

from alembic import context

from app.core.db import get_engine
from app.models import Base

if context.is_offline_mode():
    raise RuntimeError("Offline mode is not supported")

with get_engine().connect() as connection:
    context.configure(
        connection=connection,
        target_metadata=Base.metadata,
        include_schemas=True,
        compare_type=True,
    )
    with context.begin_transaction():
        context.run_migrations()
