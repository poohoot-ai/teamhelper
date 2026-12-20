"""일정 테이블 (crumbie_schema_v1.4.sql과 같다)."""

import uuid
from datetime import date, datetime, time

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    FetchedValue,
    ForeignKeyConstraint,
    Index,
    PrimaryKeyConstraint,
    String,
    Time,
    UniqueConstraint,
    Uuid,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base
from app.core.ids import uuid7


class Schedule(Base):
    __tablename__ = "schedules"
    __table_args__ = (
        PrimaryKeyConstraint("id", name="pk_schedules"),
        CheckConstraint(
            "generated_until >= starts_on",
            name="ck_schedules_generated",
        ),
        CheckConstraint(
            "schedule_type IN ('vet', 'medication', 'vaccination', 'grooming', 'hygiene', 'walk', 'exercise', 'care', 'training', 'outing', 'other')",
            name="ck_schedules_type",
        ),
        CheckConstraint(
            "ends_on IS NULL OR (rrule IS NOT NULL AND ends_on >= starts_on)",
            name="ck_schedules_ends_on",
        ),
        ForeignKeyConstraint(
            ["pet_id", "user_id"],
            ["pets.id", "pets.user_id"],
            name="fk_schedules_pet_id",
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["source_message_id"],
            ["messages.id"],
            name="fk_schedules_source_message_id",
            ondelete="SET NULL",
        ),
        ForeignKeyConstraint(
            ["created_by"],
            ["users.id"],
            name="fk_schedules_created_by",
            ondelete="SET NULL",
        ),
        Index("ix_schedules_pet_id", "pet_id"),
        Index(
            "ix_schedules_generated_until",
            "generated_until",
            postgresql_where=text("rrule IS NOT NULL"),
        ),
        Index("ix_schedules_source_message_id", "source_message_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, default=uuid7)
    user_id: Mapped[uuid.UUID] = mapped_column(Uuid)
    pet_id: Mapped[uuid.UUID] = mapped_column(Uuid)
    created_by: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    title: Mapped[str] = mapped_column(String(60))
    schedule_type: Mapped[str] = mapped_column(String(15))
    starts_on: Mapped[date] = mapped_column(Date)
    start_time: Mapped[time | None] = mapped_column(Time)
    rrule: Mapped[str | None] = mapped_column(String(200))
    ends_on: Mapped[date | None] = mapped_column(Date)
    generated_until: Mapped[date] = mapped_column(Date)
    source_message_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=text("now()")
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=text("now()"), server_onupdate=FetchedValue()
    )


class ScheduleOccurrence(Base):
    __tablename__ = "schedule_occurrences"
    __table_args__ = (
        PrimaryKeyConstraint("id", name="pk_schedule_occurrences"),
        UniqueConstraint("schedule_id", "original_date", name="uq_schedule_occurrences_original"),
        CheckConstraint(
            "status IN ('planned', 'done', 'skipped')",
            name="ck_schedule_occurrences_status",
        ),
        CheckConstraint(
            "activity_id IS NULL OR status = 'done'",
            name="ck_schedule_occurrences_activity",
        ),
        ForeignKeyConstraint(
            ["schedule_id"],
            ["schedules.id"],
            name="fk_schedule_occurrences_schedule_id",
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["activity_id"],
            ["activities.id"],
            name="fk_schedule_occurrences_activity_id",
            ondelete="SET NULL",
        ),
        Index("ix_schedule_occurrences_schedule_occurs", "schedule_id", "occurs_on"),
        Index(
            "ix_schedule_occurrences_remind_at",
            "remind_at",
            postgresql_where=text("status = 'planned'"),
        ),
        Index("ix_schedule_occurrences_activity_id", "activity_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, default=uuid7)
    schedule_id: Mapped[uuid.UUID] = mapped_column(Uuid)
    original_date: Mapped[date] = mapped_column(Date)
    occurs_on: Mapped[date] = mapped_column(Date)
    start_time: Mapped[time | None] = mapped_column(Time)
    title_override: Mapped[str | None] = mapped_column(String(60))
    status: Mapped[str] = mapped_column(String(10), server_default=text("'planned'"))
    activity_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    remind_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=text("now()")
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=text("now()"), server_onupdate=FetchedValue()
    )
