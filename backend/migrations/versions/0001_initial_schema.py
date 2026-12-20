"""첫 스키마: DB 설계서 v1.4의 33개 테이블.

docs/design/crumbie_schema_v1.4.sql을 그대로 옮긴 0001_initial_schema.sql을 실행한다.
이미 적용한 마이그레이션이므로 설계가 바뀌어도 두 파일을 고치지 않고 새 마이그레이션을 만든다.
"""

from pathlib import Path

from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None

TABLES = (
    "users",
    "auth_identities",
    "auth_sessions",
    "notification_settings",
    "email_verifications",
    "pets",
    "pet_members",
    "pet_invitations",
    "idempotency_keys",
    "conversations",
    "messages",
    "message_attachments",
    "photo_search_states",
    "activities",
    "feed_posts",
    "upload_batches",
    "photos",
    "feed_post_tags",
    "health_profiles",
    "weight_measurements",
    "health_notes",
    "medical_visits",
    "temp_documents",
    "albums",
    "schedules",
    "schedule_occurrences",
    "notifications",
    "outbound_emails",
    "guidance_events",
    "jobs",
    "ai_usage_logs",
)


def upgrade() -> None:
    sql = Path(__file__).with_suffix(".sql").read_text(encoding="utf-8")
    # 매개변수 없이 드라이버로 바로 보내 여러 문장과 $$ 함수 본문을 한 번에 실행한다.
    op.get_bind().connection.driver_connection.execute(sql)


def downgrade() -> None:
    """테이블을 모두 지운다. vector 확장은 다른 곳에서 쓸 수 있어 남긴다."""
    op.execute("DROP SCHEMA knowledge CASCADE")
    op.execute(f"DROP TABLE {', '.join(TABLES)}")
    op.execute("DROP FUNCTION set_updated_at()")
