"""건강관리 테이블 (crumbie_schema_v1.4.sql과 같다)."""

import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    FetchedValue,
    ForeignKeyConstraint,
    Index,
    Integer,
    Numeric,
    PrimaryKeyConstraint,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
    Uuid,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base
from app.core.ids import uuid7


class HealthProfile(Base):
    __tablename__ = "health_profiles"
    __table_args__ = (
        PrimaryKeyConstraint("pet_id", name="pk_health_profiles"),
        CheckConstraint(
            "allergy_status IN ('none', 'exists') AND (allergy_status IS NOT DISTINCT FROM 'exists') = (allergy_note IS NOT NULL)",
            name="ck_health_profiles_allergy",
        ),
        CheckConstraint(
            "condition_status IN ('none', 'exists') AND (condition_status IS NOT DISTINCT FROM 'exists') = (condition_note IS NOT NULL)",
            name="ck_health_profiles_condition",
        ),
        ForeignKeyConstraint(
            ["pet_id", "user_id"],
            ["pets.id", "pets.user_id"],
            name="fk_health_profiles_pet_id",
            ondelete="CASCADE",
        ),
    )

    pet_id: Mapped[uuid.UUID] = mapped_column(Uuid)
    user_id: Mapped[uuid.UUID] = mapped_column(Uuid)
    is_neutered: Mapped[bool | None] = mapped_column(Boolean)
    allergy_status: Mapped[str | None] = mapped_column(String(10))
    allergy_note: Mapped[str | None] = mapped_column(String(200))
    condition_status: Mapped[str | None] = mapped_column(String(10))
    condition_note: Mapped[str | None] = mapped_column(String(200))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=text("now()")
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=text("now()"), server_onupdate=FetchedValue()
    )


class WeightMeasurement(Base):
    __tablename__ = "weight_measurements"
    __table_args__ = (
        PrimaryKeyConstraint("id", name="pk_weight_measurements"),
        UniqueConstraint("pet_id", "measured_on", name="uq_weight_measurements_pet_day"),
        CheckConstraint(
            "weight_kg > 0 AND weight_kg <= 150",
            name="ck_weight_measurements_weight",
        ),
        CheckConstraint(
            "source IN ('chat', 'document')",
            name="ck_weight_measurements_source",
        ),
        ForeignKeyConstraint(
            ["pet_id", "user_id"],
            ["pets.id", "pets.user_id"],
            name="fk_weight_measurements_pet_id",
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["medical_visit_id"],
            ["medical_visits.id"],
            name="fk_weight_measurements_medical_visit_id",
            ondelete="SET NULL",
        ),
        ForeignKeyConstraint(
            ["source_message_id"],
            ["messages.id"],
            name="fk_weight_measurements_source_message_id",
            ondelete="SET NULL",
        ),
        ForeignKeyConstraint(
            ["created_by"],
            ["users.id"],
            name="fk_weight_measurements_created_by",
            ondelete="SET NULL",
        ),
        Index("ix_weight_measurements_medical_visit_id", "medical_visit_id"),
        Index("ix_weight_measurements_source_message_id", "source_message_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, default=uuid7)
    user_id: Mapped[uuid.UUID] = mapped_column(Uuid)
    pet_id: Mapped[uuid.UUID] = mapped_column(Uuid)
    created_by: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    measured_on: Mapped[date] = mapped_column(Date)
    weight_kg: Mapped[Decimal] = mapped_column(Numeric(5, 2))
    source: Mapped[str] = mapped_column(String(10))
    raw_text: Mapped[str | None] = mapped_column(String(200))
    medical_visit_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    source_message_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=text("now()")
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=text("now()"), server_onupdate=FetchedValue()
    )


class HealthNote(Base):
    __tablename__ = "health_notes"
    __table_args__ = (
        PrimaryKeyConstraint("id", name="pk_health_notes"),
        UniqueConstraint("source_message_id", "item_index", name="uq_health_notes_source_item"),
        CheckConstraint(
            "note_type IN ('symptom', 'medication', 'other')",
            name="ck_health_notes_type",
        ),
        ForeignKeyConstraint(
            ["pet_id", "user_id"],
            ["pets.id", "pets.user_id"],
            name="fk_health_notes_pet_id",
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["medical_visit_id"],
            ["medical_visits.id"],
            name="fk_health_notes_medical_visit_id",
            ondelete="SET NULL",
        ),
        ForeignKeyConstraint(
            ["source_message_id"],
            ["messages.id"],
            name="fk_health_notes_source_message_id",
            ondelete="SET NULL",
        ),
        ForeignKeyConstraint(
            ["created_by"],
            ["users.id"],
            name="fk_health_notes_created_by",
            ondelete="SET NULL",
        ),
        Index("ix_health_notes_pet_noted", "pet_id", text("noted_on DESC")),
        Index("ix_health_notes_medical_visit_id", "medical_visit_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, default=uuid7)
    user_id: Mapped[uuid.UUID] = mapped_column(Uuid)
    pet_id: Mapped[uuid.UUID] = mapped_column(Uuid)
    created_by: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    noted_on: Mapped[date] = mapped_column(Date)
    note_type: Mapped[str] = mapped_column(String(15))
    content: Mapped[str] = mapped_column(Text)
    medical_visit_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    source_message_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    item_index: Mapped[int] = mapped_column(SmallInteger, server_default=text("0"))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=text("now()")
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=text("now()"), server_onupdate=FetchedValue()
    )


class MedicalVisit(Base):
    __tablename__ = "medical_visits"
    __table_args__ = (
        PrimaryKeyConstraint("id", name="pk_medical_visits"),
        CheckConstraint(
            "visit_type IN ('consultation', 'test', 'prescription', 'vaccination')",
            name="ck_medical_visits_type",
        ),
        CheckConstraint(
            "document_type IN ('diagnosis', 'test_result', 'prescription', 'other')",
            name="ck_medical_visits_document_type",
        ),
        CheckConstraint(
            "jsonb_typeof(items) = 'array'",
            name="ck_medical_visits_items",
        ),
        CheckConstraint(
            "entry_method IN ('extracted', 'manual')",
            name="ck_medical_visits_entry_method",
        ),
        ForeignKeyConstraint(
            ["pet_id", "user_id"],
            ["pets.id", "pets.user_id"],
            name="fk_medical_visits_pet_id",
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["activity_id"],
            ["activities.id"],
            name="fk_medical_visits_activity_id",
            ondelete="SET NULL",
        ),
        ForeignKeyConstraint(
            ["created_by"],
            ["users.id"],
            name="fk_medical_visits_created_by",
            ondelete="SET NULL",
        ),
        Index("ix_medical_visits_pet_visited", "pet_id", text("visited_on DESC"), "hospital_name"),
        Index("ix_medical_visits_activity_id", "activity_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, default=uuid7)
    user_id: Mapped[uuid.UUID] = mapped_column(Uuid)
    pet_id: Mapped[uuid.UUID] = mapped_column(Uuid)
    created_by: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    activity_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    visited_on: Mapped[date] = mapped_column(Date)
    hospital_name: Mapped[str | None] = mapped_column(String(100))
    visit_type: Mapped[str] = mapped_column(String(20))
    summary: Mapped[str] = mapped_column(String(500))
    items: Mapped[Any] = mapped_column(
        JSONB(none_as_null=True), server_default=text("'[]'"), nullable=False
    )
    document_type: Mapped[str] = mapped_column(String(20))
    entry_method: Mapped[str] = mapped_column(String(10), server_default=text("'extracted'"))
    approved_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=text("now()")
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=text("now()"), server_onupdate=FetchedValue()
    )


class TempDocument(Base):
    __tablename__ = "temp_documents"
    __table_args__ = (
        PrimaryKeyConstraint("id", name="pk_temp_documents"),
        CheckConstraint(
            "kind IN ('medical_document', 'audio')",
            name="ck_temp_documents_kind",
        ),
        CheckConstraint(
            "status IN ('uploaded', 'processing', 'needs_confirmation', 'review', 'completed', 'cancelled', 'failed', 'expired')",
            name="ck_temp_documents_status",
        ),
        CheckConstraint(
            "status NOT IN ('completed', 'cancelled', 'failed', 'expired') OR (storage_key IS NULL AND masked_storage_key IS NULL AND draft IS NULL AND disposed_at IS NOT NULL)",
            name="ck_temp_documents_disposed",
        ),
        ForeignKeyConstraint(
            ["pet_id", "user_id"],
            ["pets.id", "pets.user_id"],
            name="fk_temp_documents_pet_id",
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["medical_visit_id"],
            ["medical_visits.id"],
            name="fk_temp_documents_medical_visit_id",
            ondelete="SET NULL",
        ),
        Index(
            "ix_temp_documents_expires_at",
            "expires_at",
            postgresql_where=text("disposed_at IS NULL"),
        ),
        Index("ix_temp_documents_pet_id", "pet_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, default=uuid7)
    user_id: Mapped[uuid.UUID] = mapped_column(Uuid)
    pet_id: Mapped[uuid.UUID] = mapped_column(Uuid)
    kind: Mapped[str] = mapped_column(String(20))
    status: Mapped[str] = mapped_column(String(20), server_default=text("'uploaded'"))
    storage_key: Mapped[str | None] = mapped_column(String(255))
    masked_storage_key: Mapped[str | None] = mapped_column(String(255))
    mime_type: Mapped[str] = mapped_column(String(50))
    draft: Mapped[Any] = mapped_column(JSONB(none_as_null=True), nullable=True)
    masked_count: Mapped[int] = mapped_column(Integer, server_default=text("0"))
    consented_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    error_code: Mapped[str | None] = mapped_column(String(50))
    medical_visit_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    disposed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=text("now()")
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=text("now()"), server_onupdate=FetchedValue()
    )
