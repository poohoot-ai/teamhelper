"""챗봇 테이블 (crumbie_schema_v1.4.sql과 같다)."""

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    FetchedValue,
    ForeignKeyConstraint,
    Index,
    PrimaryKeyConstraint,
    String,
    Text,
    UniqueConstraint,
    Uuid,
    text,
)
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base
from app.core.ids import uuid7


class Conversation(Base):
    __tablename__ = "conversations"
    __table_args__ = (
        PrimaryKeyConstraint("id", name="pk_conversations"),
        CheckConstraint(
            "state IN ('idle', 'awaiting_clarification')",
            name="ck_conversations_state",
        ),
        CheckConstraint(
            "(state = 'awaiting_clarification') = (pending_payload IS NOT NULL)",
            name="ck_conversations_pending",
        ),
        ForeignKeyConstraint(
            ["pet_id", "user_id"],
            ["pets.id", "pets.user_id"],
            name="fk_conversations_pet_id",
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["created_by"],
            ["users.id"],
            name="fk_conversations_created_by",
            ondelete="SET NULL",
        ),
        Index("ix_conversations_pet_last", "pet_id", text("last_message_at DESC")),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, default=uuid7)
    user_id: Mapped[uuid.UUID] = mapped_column(Uuid)
    pet_id: Mapped[uuid.UUID] = mapped_column(Uuid)
    created_by: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    title: Mapped[str] = mapped_column(String(60), server_default=text("'새 대화'"))
    state: Mapped[str] = mapped_column(String(30), server_default=text("'idle'"))
    pending_payload: Mapped[Any] = mapped_column(JSONB(none_as_null=True), nullable=True)
    follow_up: Mapped[Any] = mapped_column(JSONB(none_as_null=True), nullable=True)
    last_message_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=text("now()")
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=text("now()"), server_onupdate=FetchedValue()
    )


class Message(Base):
    __tablename__ = "messages"
    __table_args__ = (
        PrimaryKeyConstraint("id", name="pk_messages"),
        CheckConstraint(
            "role IN ('user', 'assistant')",
            name="ck_messages_role",
        ),
        CheckConstraint(
            "(role = 'user') = (input_source IS NOT NULL) AND input_source IN ('text', 'voice')",
            name="ck_messages_input_source",
        ),
        ForeignKeyConstraint(
            ["conversation_id"],
            ["conversations.id"],
            name="fk_messages_conversation_id",
            ondelete="CASCADE",
        ),
        Index("ix_messages_conversation_created", "conversation_id", "created_at", "id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, default=uuid7)
    conversation_id: Mapped[uuid.UUID] = mapped_column(Uuid)
    role: Mapped[str] = mapped_column(String(10))
    content: Mapped[str] = mapped_column(Text)
    input_source: Mapped[str | None] = mapped_column(String(10))
    intents: Mapped[list[str] | None] = mapped_column(ARRAY(Text))
    result: Mapped[Any] = mapped_column(JSONB(none_as_null=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=text("now()")
    )


class MessageAttachment(Base):
    __tablename__ = "message_attachments"
    __table_args__ = (
        PrimaryKeyConstraint("id", name="pk_message_attachments"),
        CheckConstraint(
            "kind IN ('photo', 'document', 'audio')",
            name="ck_message_attachments_kind",
        ),
        CheckConstraint(
            "CASE WHEN kind = 'photo' THEN temp_document_id IS NULL ELSE photo_id IS NULL END",
            name="ck_message_attachments_target",
        ),
        ForeignKeyConstraint(
            ["message_id"],
            ["messages.id"],
            name="fk_message_attachments_message_id",
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["photo_id"],
            ["photos.id"],
            name="fk_message_attachments_photo_id",
            ondelete="SET NULL",
        ),
        ForeignKeyConstraint(
            ["temp_document_id"],
            ["temp_documents.id"],
            name="fk_message_attachments_temp_document_id",
            ondelete="SET NULL",
        ),
        Index("ix_message_attachments_message_id", "message_id"),
        Index("ix_message_attachments_photo_id", "photo_id"),
        Index("ix_message_attachments_temp_document_id", "temp_document_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, default=uuid7)
    message_id: Mapped[uuid.UUID] = mapped_column(Uuid)
    kind: Mapped[str] = mapped_column(String(10))
    photo_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    temp_document_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=text("now()")
    )


class PhotoSearchState(Base):
    __tablename__ = "photo_search_states"
    __table_args__ = (
        PrimaryKeyConstraint("conversation_id", name="pk_photo_search_states"),
        ForeignKeyConstraint(
            ["conversation_id"],
            ["conversations.id"],
            name="fk_photo_search_states_conversation_id",
            ondelete="CASCADE",
        ),
    )

    conversation_id: Mapped[uuid.UUID] = mapped_column(Uuid)
    conditions: Mapped[Any] = mapped_column(JSONB(none_as_null=True), nullable=False)
    result_post_ids: Mapped[list[uuid.UUID]] = mapped_column(
        ARRAY(Uuid), server_default=text("'{}'")
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=text("now()")
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=text("now()"), server_onupdate=FetchedValue()
    )


class GuidanceEvent(Base):
    __tablename__ = "guidance_events"
    __table_args__ = (
        PrimaryKeyConstraint("id", name="pk_guidance_events"),
        UniqueConstraint("pet_id", "dedupe_key", name="uq_guidance_events_dedupe"),
        CheckConstraint(
            "evidence_status IN ('found', 'not_found', 'error')",
            name="ck_guidance_events_evidence",
        ),
        CheckConstraint(
            "event_type IN ('food_warning', 'food_answer', 'disease_answer', 'life_stage_card')",
            name="ck_guidance_events_type",
        ),
        CheckConstraint(
            "event_type NOT IN ('food_warning', 'life_stage_card') OR dedupe_key IS NOT NULL",
            name="ck_guidance_events_dedupe",
        ),
        ForeignKeyConstraint(
            ["pet_id", "user_id"],
            ["pets.id", "pets.user_id"],
            name="fk_guidance_events_pet_id",
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["message_id"],
            ["messages.id"],
            name="fk_guidance_events_message_id",
            ondelete="SET NULL",
        ),
        ForeignKeyConstraint(
            ["knowledge_document_id"],
            ["knowledge.knowledge_documents.id"],
            name="fk_guidance_events_knowledge_document_id",
            ondelete="SET NULL",
        ),
        Index("ix_guidance_events_message_id", "message_id"),
        Index("ix_guidance_events_knowledge_document_id", "knowledge_document_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, default=uuid7)
    user_id: Mapped[uuid.UUID] = mapped_column(Uuid)
    pet_id: Mapped[uuid.UUID] = mapped_column(Uuid)
    event_type: Mapped[str] = mapped_column(String(20))
    evidence_status: Mapped[str] = mapped_column(String(10))
    message_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    knowledge_document_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    dedupe_key: Mapped[str | None] = mapped_column(String(200))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=text("now()")
    )
