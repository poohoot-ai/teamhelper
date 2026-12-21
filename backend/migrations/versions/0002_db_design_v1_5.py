"""DB 설계서 v1.5 반영.

- 앨범 즉시 내려받기(팀 v1.4.1): albums.expires_at, 'expired' 상태,
  notifications.album_id, 'album_ready' 알림 유형을 없앤다.
- 실시간 음성 인식(시스템 아키텍처 v1.1): 음성은 서버를 거치지 않으므로
  temp_documents와 message_attachments의 'audio' 종류를 없앤다.

없어지는 값을 쓰는 행은 기능이 아직 없어 생기지 않지만, 제약을 바꾸기 전에 지운다.
"""

from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def _replace_check(table: str, name: str, condition: str) -> None:
    op.execute(f"ALTER TABLE {table} DROP CONSTRAINT {name}")
    op.execute(f"ALTER TABLE {table} ADD CONSTRAINT {name} CHECK ({condition})")


def upgrade() -> None:
    op.execute("DELETE FROM message_attachments WHERE kind = 'audio'")
    _replace_check(
        "message_attachments", "ck_message_attachments_kind", "kind IN ('photo', 'document')"
    )
    op.execute("DELETE FROM temp_documents WHERE kind = 'audio'")
    _replace_check("temp_documents", "ck_temp_documents_kind", "kind IN ('medical_document')")

    op.execute("DELETE FROM notifications WHERE notification_type = 'album_ready'")
    op.execute("DROP INDEX ix_notifications_album_id")
    op.execute("ALTER TABLE notifications DROP CONSTRAINT fk_notifications_album_id")
    op.execute("ALTER TABLE notifications DROP COLUMN album_id")
    _replace_check(
        "notifications",
        "ck_notifications_type",
        "notification_type IN ('schedule', 'anniversary', 'inactive', 'memory_recall', "
        "'stats_report')",
    )

    op.execute("DELETE FROM albums WHERE status = 'expired'")
    op.execute("DROP INDEX ix_albums_expires_at")
    op.execute("ALTER TABLE albums DROP COLUMN expires_at")
    _replace_check(
        "albums",
        "ck_albums_status",
        "status IN ('preparing', 'review', 'rendering', 'completed', 'failed')",
    )


def downgrade() -> None:
    """0001의 모양으로 되돌린다. 지운 행은 되살리지 않는다."""
    _replace_check(
        "albums",
        "ck_albums_status",
        "status IN ('preparing', 'review', 'rendering', 'completed', 'failed', 'expired')",
    )
    # 되돌릴 때 기존 앨범은 7일 뒤 만료로 채운다.
    op.execute("ALTER TABLE albums ADD COLUMN expires_at timestamptz")
    op.execute("UPDATE albums SET expires_at = created_at + interval '7 days'")
    op.execute("ALTER TABLE albums ALTER COLUMN expires_at SET NOT NULL")
    op.execute(
        "CREATE INDEX ix_albums_expires_at ON albums (expires_at) WHERE status <> 'expired'"
    )

    _replace_check(
        "notifications",
        "ck_notifications_type",
        "notification_type IN ('schedule', 'anniversary', 'album_ready', 'inactive', "
        "'memory_recall', 'stats_report')",
    )
    op.execute("ALTER TABLE notifications ADD COLUMN album_id uuid")
    op.execute(
        "ALTER TABLE notifications ADD CONSTRAINT fk_notifications_album_id"
        " FOREIGN KEY (album_id) REFERENCES albums (id) ON DELETE SET NULL"
    )
    op.execute("CREATE INDEX ix_notifications_album_id ON notifications (album_id)")

    _replace_check(
        "temp_documents", "ck_temp_documents_kind", "kind IN ('medical_document', 'audio')"
    )
    _replace_check(
        "message_attachments",
        "ck_message_attachments_kind",
        "kind IN ('photo', 'document', 'audio')",
    )
