"""앨범(P1) 테이블 (crumbie_schema_v1.4.sql과 같다)."""

import uuid
from datetime import date, datetime
from typing import Any

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    FetchedValue,
    ForeignKeyConstraint,
    Index,
    PrimaryKeyConstraint,
    String,
    Uuid,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base
from app.core.ids import uuid7


class Album(Base):
    __tablename__ = "albums"
    __table_args__ = (
        PrimaryKeyConstraint("id", name="pk_albums"),
        CheckConstraint(
            "status IN ('preparing', 'review', 'rendering', 'completed', 'failed', 'expired')",
            name="ck_albums_status",
        ),
        CheckConstraint(
            "(status = 'completed') = (storage_key IS NOT NULL) AND (status <> 'completed' OR completed_at IS NOT NULL)",
            name="ck_albums_completed",
        ),
        CheckConstraint(
            "period_start <= period_end",
            name="ck_albums_period",
        ),
        CheckConstraint(
            "jsonb_typeof(pages) = 'array'",
            name="ck_albums_pages",
        ),
        ForeignKeyConstraint(
            ["pet_id", "user_id"],
            ["pets.id", "pets.user_id"],
            name="fk_albums_pet_id",
            ondelete="CASCADE",
        ),
        Index("ix_albums_pet_id", "pet_id", text("created_at DESC")),
        Index("ix_albums_expires_at", "expires_at", postgresql_where=text("status <> 'expired'")),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, default=uuid7)
    user_id: Mapped[uuid.UUID] = mapped_column(Uuid)
    pet_id: Mapped[uuid.UUID] = mapped_column(Uuid)
    status: Mapped[str] = mapped_column(String(15), server_default=text("'preparing'"))
    title: Mapped[str] = mapped_column(String(50))
    topic: Mapped[str | None] = mapped_column(String(50))
    period_start: Mapped[date] = mapped_column(Date)
    period_end: Mapped[date] = mapped_column(Date)
    pages: Mapped[Any] = mapped_column(
        JSONB(none_as_null=True), server_default=text("'[]'"), nullable=False
    )
    storage_key: Mapped[str | None] = mapped_column(String(255))
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    error_code: Mapped[str | None] = mapped_column(String(50))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=text("now()")
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=text("now()"), server_onupdate=FetchedValue()
    )
