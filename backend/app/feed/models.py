"""통합 피드·사진 테이블 (crumbie_schema_v1.4.sql과 같다)."""

import uuid
from datetime import date, datetime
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


class FeedPost(Base):
    __tablename__ = "feed_posts"
    __table_args__ = (
        PrimaryKeyConstraint("id", name="pk_feed_posts"),
        UniqueConstraint("id", "pet_id", name="uq_feed_posts_id_pet_id"),
        UniqueConstraint("source_message_id", "item_index", name="uq_feed_posts_source_item"),
        CheckConstraint(
            "activity_date_source IN ('user', 'posting_default')",
            name="ck_feed_posts_date_source",
        ),
        ForeignKeyConstraint(
            ["pet_id", "user_id"],
            ["pets.id", "pets.user_id"],
            name="fk_feed_posts_pet_id",
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["created_by"],
            ["users.id"],
            name="fk_feed_posts_created_by",
            ondelete="SET NULL",
        ),
        ForeignKeyConstraint(
            ["activity_id"],
            ["activities.id"],
            name="fk_feed_posts_activity_id",
            ondelete="SET NULL",
        ),
        ForeignKeyConstraint(
            ["source_message_id"],
            ["messages.id"],
            name="fk_feed_posts_source_message_id",
            ondelete="SET NULL",
        ),
        Index("ix_feed_posts_pet_date", "pet_id", text("activity_date DESC"), text("id DESC")),
        Index("ix_feed_posts_activity_id", "activity_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, default=uuid7)
    user_id: Mapped[uuid.UUID] = mapped_column(Uuid)
    pet_id: Mapped[uuid.UUID] = mapped_column(Uuid)
    activity_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    content: Mapped[str | None] = mapped_column(Text)
    activity_date: Mapped[date] = mapped_column(Date)
    activity_date_source: Mapped[str] = mapped_column(String(20))
    created_by: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    posted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    source_message_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    item_index: Mapped[int] = mapped_column(SmallInteger, server_default=text("0"))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=text("now()")
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=text("now()"), server_onupdate=FetchedValue()
    )


class FeedPostTag(Base):
    __tablename__ = "feed_post_tags"
    __table_args__ = (
        PrimaryKeyConstraint("post_id", "tag", name="pk_feed_post_tags"),
        CheckConstraint(
            "origin IN ('auto', 'ai', 'manual')",
            name="ck_feed_post_tags_origin",
        ),
        ForeignKeyConstraint(
            ["post_id"],
            ["feed_posts.id"],
            name="fk_feed_post_tags_post_id",
            ondelete="CASCADE",
        ),
    )

    post_id: Mapped[uuid.UUID] = mapped_column(Uuid)
    tag: Mapped[str] = mapped_column(String(20))
    origin: Mapped[str] = mapped_column(String(10))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=text("now()")
    )


class UploadBatch(Base):
    __tablename__ = "upload_batches"
    __table_args__ = (
        PrimaryKeyConstraint("id", name="pk_upload_batches"),
        UniqueConstraint("message_id", name="uq_upload_batches_message_id"),
        CheckConstraint(
            "status IN ('reviewing', 'awaiting_confirmation', 'completed', 'cancelled')",
            name="ck_upload_batches_status",
        ),
        CheckConstraint(
            "(status = 'completed') = (completed_at IS NOT NULL)",
            name="ck_upload_batches_completed",
        ),
        CheckConstraint(
            "status NOT IN ('completed', 'cancelled') OR proposal IS NULL",
            name="ck_upload_batches_proposal",
        ),
        ForeignKeyConstraint(
            ["pet_id", "user_id"],
            ["pets.id", "pets.user_id"],
            name="fk_upload_batches_pet_id",
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["message_id"],
            ["messages.id"],
            name="fk_upload_batches_message_id",
            ondelete="SET NULL",
        ),
        Index("ix_upload_batches_pet_created", "pet_id", text("created_at DESC")),
        Index(
            "ix_upload_batches_expires_at",
            "expires_at",
            postgresql_where=text("status IN ('reviewing', 'awaiting_confirmation')"),
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, default=uuid7)
    user_id: Mapped[uuid.UUID] = mapped_column(Uuid)
    pet_id: Mapped[uuid.UUID] = mapped_column(Uuid)
    message_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    status: Mapped[str] = mapped_column(String(25), server_default=text("'reviewing'"))
    proposal: Mapped[Any] = mapped_column(JSONB(none_as_null=True), nullable=True)
    proposed_group_count: Mapped[int | None] = mapped_column(SmallInteger)
    was_corrected: Mapped[bool | None] = mapped_column(Boolean)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=text("now()")
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=text("now()"), server_onupdate=FetchedValue()
    )


class Photo(Base):
    __tablename__ = "photos"
    __table_args__ = (
        PrimaryKeyConstraint("id", name="pk_photos"),
        UniqueConstraint("post_id", "position", name="uq_photos_post_position"),
        UniqueConstraint("batch_id", "batch_position", name="uq_photos_batch_position"),
        CheckConstraint(
            "(taken_on IS NULL) = (taken_source IS NULL)",
            name="ck_photos_taken",
        ),
        CheckConstraint(
            "taken_source IN ('user', 'exif')",
            name="ck_photos_taken_source",
        ),
        CheckConstraint(
            "width > 0 AND height > 0 AND size_bytes > 0",
            name="ck_photos_size",
        ),
        CheckConstraint(
            "position BETWEEN 1 AND 10",
            name="ck_photos_position",
        ),
        CheckConstraint(
            "review_status IN ('pending', 'passed', 'needs_check', 'failed')",
            name="ck_photos_review_status",
        ),
        CheckConstraint(
            "(review_status = 'pending') = (reviewed_at IS NULL)",
            name="ck_photos_reviewed",
        ),
        CheckConstraint(
            "(review_status IN ('needs_check', 'failed')) = (review_reason IS NOT NULL)",
            name="ck_photos_review_reason",
        ),
        CheckConstraint(
            "batch_position BETWEEN 1 AND 10",
            name="ck_photos_batch_position",
        ),
        CheckConstraint(
            "(post_id IS NULL) = (position IS NULL)",
            name="ck_photos_post_position",
        ),
        CheckConstraint(
            "post_id IS NULL OR analysis IS NULL",
            name="ck_photos_analysis",
        ),
        ForeignKeyConstraint(
            ["pet_id", "user_id"],
            ["pets.id", "pets.user_id"],
            name="fk_photos_pet_id",
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["post_id", "pet_id"],
            ["feed_posts.id", "feed_posts.pet_id"],
            name="fk_photos_post_id",
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["batch_id"],
            ["upload_batches.id"],
            name="fk_photos_batch_id",
            ondelete="SET NULL",
        ),
        Index("ix_photos_pet_posted", "pet_id", text("posted_at DESC"), text("id DESC")),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, default=uuid7)
    user_id: Mapped[uuid.UUID] = mapped_column(Uuid)
    pet_id: Mapped[uuid.UUID] = mapped_column(Uuid)
    batch_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    batch_position: Mapped[int] = mapped_column(SmallInteger)
    post_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    position: Mapped[int | None] = mapped_column(SmallInteger)
    storage_key: Mapped[str] = mapped_column(String(255))
    thumbnail_key: Mapped[str] = mapped_column(String(255))
    mime_type: Mapped[str] = mapped_column(String(50))
    width: Mapped[int] = mapped_column(Integer)
    height: Mapped[int] = mapped_column(Integer)
    size_bytes: Mapped[int] = mapped_column(Integer)
    review_status: Mapped[str] = mapped_column(String(15), server_default=text("'pending'"))
    review_reason: Mapped[str | None] = mapped_column(String(50))
    analysis: Mapped[Any] = mapped_column(JSONB(none_as_null=True), nullable=True)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    comment: Mapped[str | None] = mapped_column(String(200))
    taken_on: Mapped[date | None] = mapped_column(Date)
    taken_source: Mapped[str | None] = mapped_column(String(10))
    posted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=text("now()")
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=text("now()"), server_onupdate=FetchedValue()
    )
