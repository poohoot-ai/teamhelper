"""알림 테이블 (crumbie_schema_v1.4.sql과 같다)."""

import uuid
from datetime import date, datetime

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    FetchedValue,
    ForeignKeyConstraint,
    Index,
    PrimaryKeyConstraint,
    SmallInteger,
    String,
    UniqueConstraint,
    Uuid,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base
from app.core.ids import uuid7


class Notification(Base):
    __tablename__ = "notifications"
    __table_args__ = (
        PrimaryKeyConstraint("id", name="pk_notifications"),
        UniqueConstraint("user_id", "dedupe_key", name="uq_notifications_dedupe"),
        CheckConstraint(
            "notification_type <> 'schedule' OR target_date IS NOT NULL",
            name="ck_notifications_schedule",
        ),
        CheckConstraint(
            "notification_type IN ('schedule', 'anniversary', 'album_ready', 'inactive', 'memory_recall', 'stats_report')",
            name="ck_notifications_type",
        ),
        ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name="fk_notifications_user_id",
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["occurrence_id"],
            ["schedule_occurrences.id"],
            name="fk_notifications_occurrence_id",
            ondelete="SET NULL",
        ),
        ForeignKeyConstraint(
            ["pet_id"],
            ["pets.id"],
            name="fk_notifications_pet_id",
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["email_id"],
            ["outbound_emails.id"],
            name="fk_notifications_email_id",
            ondelete="SET NULL",
        ),
        ForeignKeyConstraint(
            ["album_id"],
            ["albums.id"],
            name="fk_notifications_album_id",
            ondelete="SET NULL",
        ),
        Index("ix_notifications_user_created", "user_id", text("created_at DESC")),
        Index("ix_notifications_user_unread", "user_id", postgresql_where=text("read_at IS NULL")),
        Index("ix_notifications_occurrence_id", "occurrence_id"),
        Index("ix_notifications_pet_id", "pet_id"),
        Index("ix_notifications_email_id", "email_id"),
        Index("ix_notifications_created_at", "created_at"),
        Index("ix_notifications_album_id", "album_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, default=uuid7)
    user_id: Mapped[uuid.UUID] = mapped_column(Uuid)
    pet_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    notification_type: Mapped[str] = mapped_column(String(20))
    occurrence_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    album_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    email_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    dedupe_key: Mapped[str] = mapped_column(String(100))
    remind_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    title: Mapped[str] = mapped_column(String(160))
    body: Mapped[str] = mapped_column(String(500))
    target_date: Mapped[date | None] = mapped_column(Date)
    read_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=text("now()")
    )


class OutboundEmail(Base):
    __tablename__ = "outbound_emails"
    __table_args__ = (
        PrimaryKeyConstraint("id", name="pk_outbound_emails"),
        UniqueConstraint("user_id", "bundle_key", name="uq_outbound_emails_bundle"),
        CheckConstraint(
            "status IN ('pending', 'sent', 'failed', 'cancelled')",
            name="ck_outbound_emails_status",
        ),
        CheckConstraint(
            "(status = 'sent') = (sent_at IS NOT NULL)",
            name="ck_outbound_emails_sent",
        ),
        CheckConstraint(
            "attempts BETWEEN 0 AND 2",
            name="ck_outbound_emails_attempts",
        ),
        CheckConstraint(
            "operator_notified_at IS NULL OR status = 'failed'",
            name="ck_outbound_emails_operator",
        ),
        ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name="fk_outbound_emails_user_id",
            ondelete="CASCADE",
        ),
        Index(
            "ix_outbound_emails_next_attempt",
            "next_attempt_at",
            postgresql_where=text("status = 'pending'"),
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, default=uuid7)
    user_id: Mapped[uuid.UUID] = mapped_column(Uuid)
    bundle_key: Mapped[str] = mapped_column(String(100))
    status: Mapped[str] = mapped_column(String(10), server_default=text("'pending'"))
    attempts: Mapped[int] = mapped_column(SmallInteger, server_default=text("0"))
    next_attempt_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=text("now()")
    )
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    operator_notified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    error_code: Mapped[str | None] = mapped_column(String(50))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=text("now()")
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=text("now()"), server_onupdate=FetchedValue()
    )
