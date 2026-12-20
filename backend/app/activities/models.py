"""활동 테이블 (crumbie_schema_v1.4.sql과 같다)."""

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
    SmallInteger,
    String,
    Text,
    Time,
    UniqueConstraint,
    Uuid,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base
from app.core.ids import uuid7


class Activity(Base):
    __tablename__ = "activities"
    __table_args__ = (
        PrimaryKeyConstraint("id", name="pk_activities"),
        UniqueConstraint("source_message_id", "item_index", name="uq_activities_source_item"),
        CheckConstraint(
            "activity_type IN ('walk', 'vet', 'grooming', 'other')",
            name="ck_activities_type",
        ),
        CheckConstraint(
            "time_of_day IN ('morning', 'afternoon', 'evening')",
            name="ck_activities_time_of_day",
        ),
        CheckConstraint(
            "date_source IN ('user', 'posting_default', 'document')",
            name="ck_activities_date_source",
        ),
        CheckConstraint(
            "input_source IN ('text', 'voice', 'document')",
            name="ck_activities_input_source",
        ),
        CheckConstraint(
            "(input_source = 'document') = (raw_text IS NULL)",
            name="ck_activities_raw_text",
        ),
        ForeignKeyConstraint(
            ["pet_id", "user_id"],
            ["pets.id", "pets.user_id"],
            name="fk_activities_pet_id",
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["source_message_id"],
            ["messages.id"],
            name="fk_activities_source_message_id",
            ondelete="SET NULL",
        ),
        ForeignKeyConstraint(
            ["created_by"],
            ["users.id"],
            name="fk_activities_created_by",
            ondelete="SET NULL",
        ),
        Index("ix_activities_pet_occurred", "pet_id", text("occurred_on DESC")),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, default=uuid7)
    user_id: Mapped[uuid.UUID] = mapped_column(Uuid)
    pet_id: Mapped[uuid.UUID] = mapped_column(Uuid)
    created_by: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    activity_type: Mapped[str] = mapped_column(String(20))
    title: Mapped[str] = mapped_column(String(60))
    description: Mapped[str | None] = mapped_column(Text)
    raw_text: Mapped[str | None] = mapped_column(Text)
    occurred_on: Mapped[date] = mapped_column(Date)
    date_source: Mapped[str] = mapped_column(String(20))
    time_of_day: Mapped[str | None] = mapped_column(String(10))
    occurred_time: Mapped[time | None] = mapped_column(Time)
    posted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    input_source: Mapped[str] = mapped_column(String(10))
    source_message_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    item_index: Mapped[int] = mapped_column(SmallInteger, server_default=text("0"))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=text("now()")
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=text("now()"), server_onupdate=FetchedValue()
    )
