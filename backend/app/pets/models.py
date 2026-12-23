"""반려동물 테이블 (crumbie_schema_v1.5.sql과 같다)."""

import uuid
from datetime import date, datetime

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    FetchedValue,
    ForeignKeyConstraint,
    Index,
    Integer,
    PrimaryKeyConstraint,
    String,
    UniqueConstraint,
    Uuid,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base
from app.core.ids import uuid7


class Pet(Base):
    __tablename__ = "pets"
    __table_args__ = (
        PrimaryKeyConstraint("id", name="pk_pets"),
        UniqueConstraint("user_id", name="uq_pets_user_id"),
        UniqueConstraint("id", "user_id", name="uq_pets_id_user_id"),
        CheckConstraint(
            "char_length(btrim(name)) >= 1",
            name="ck_pets_name",
        ),
        CheckConstraint(
            "species IN ('dog', 'cat')",
            name="ck_pets_species",
        ),
        CheckConstraint(
            "age_unit IN ('year', 'month')",
            name="ck_pets_age_unit",
        ),
        CheckConstraint(
            "age_value BETWEEN 0 AND 480",
            name="ck_pets_age_value",
        ),
        CheckConstraint(
            "status IN ('living', 'transferred', 'adopted_out', 'deceased')",
            name="ck_pets_status",
        ),
        CheckConstraint(
            "(status = 'living') OR (status_changed_on IS NOT NULL)",
            name="ck_pets_status_changed",
        ),
        ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name="fk_pets_user_id",
            ondelete="CASCADE",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, default=uuid7)
    user_id: Mapped[uuid.UUID] = mapped_column(Uuid)
    name: Mapped[str] = mapped_column(String(20))
    species: Mapped[str] = mapped_column(String(10))
    age_value: Mapped[int] = mapped_column(Integer)
    age_unit: Mapped[str] = mapped_column(String(10))
    age_reference_date: Mapped[date] = mapped_column(Date)
    birth_date: Mapped[date | None] = mapped_column(Date)
    adopted_on: Mapped[date | None] = mapped_column(Date)
    status: Mapped[str] = mapped_column(String(15), server_default=text("'living'"))
    status_changed_on: Mapped[date | None] = mapped_column(Date)
    profile_photo_key: Mapped[str | None] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=text("now()")
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=text("now()"), server_onupdate=FetchedValue()
    )


class PetMember(Base):
    __tablename__ = "pet_members"
    __table_args__ = (
        PrimaryKeyConstraint("pet_id", "user_id", name="pk_pet_members"),
        UniqueConstraint("pet_id", name="uq_pet_members_pet_id"),
        ForeignKeyConstraint(
            ["pet_id"],
            ["pets.id"],
            name="fk_pet_members_pet_id",
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name="fk_pet_members_user_id",
            ondelete="CASCADE",
        ),
        Index("ix_pet_members_user_id", "user_id"),
    )

    pet_id: Mapped[uuid.UUID] = mapped_column(Uuid)
    user_id: Mapped[uuid.UUID] = mapped_column(Uuid)
    joined_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=text("now()")
    )


class PetInvitation(Base):
    __tablename__ = "pet_invitations"
    __table_args__ = (
        PrimaryKeyConstraint("id", name="pk_pet_invitations"),
        UniqueConstraint("token_hash", name="uq_pet_invitations_token_hash"),
        ForeignKeyConstraint(
            ["pet_id"],
            ["pets.id"],
            name="fk_pet_invitations_pet_id",
            ondelete="CASCADE",
        ),
        Index("ix_pet_invitations_pet_id", "pet_id", text("created_at DESC")),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, default=uuid7)
    pet_id: Mapped[uuid.UUID] = mapped_column(Uuid)
    token_hash: Mapped[str] = mapped_column(String(64))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    accepted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=text("now()")
    )
