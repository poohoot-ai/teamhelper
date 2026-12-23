"""지식(RAG) 테이블 (crumbie_schema_v1.5.sql과 같다)."""

import uuid
from datetime import date, datetime
from typing import Any

from pgvector.sqlalchemy import Vector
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
    Text,
    UniqueConstraint,
    Uuid,
    text,
)
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base
from app.core.ids import uuid7


class KnowledgeDocument(Base):
    __tablename__ = "knowledge_documents"
    __table_args__ = (
        PrimaryKeyConstraint("id", name="pk_knowledge_documents"),
        UniqueConstraint("doc_key", name="uq_knowledge_documents_doc_key"),
        CheckConstraint(
            "category IN ('food', 'disease')",
            name="ck_knowledge_documents_category",
        ),
        CheckConstraint(
            "species IN ('dog', 'cat', 'both')",
            name="ck_knowledge_documents_species",
        ),
        CheckConstraint(
            "review_status = 'pending' OR (review_status = 'reviewed' AND reviewed_by IS NOT NULL AND reviewed_on IS NOT NULL)",
            name="ck_knowledge_documents_review",
        ),
        Index(
            "ix_knowledge_documents_lookup",
            "category",
            "subject",
            postgresql_where=text("review_status = 'reviewed'"),
        ),
        {"schema": "knowledge"},
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, default=uuid7)
    doc_key: Mapped[str] = mapped_column(String(200))
    category: Mapped[str] = mapped_column(String(10))
    species: Mapped[str] = mapped_column(String(5))
    subject: Mapped[str] = mapped_column(String(100))
    aliases: Mapped[list[str]] = mapped_column(ARRAY(Text), server_default=text("'{}'"))
    life_stages: Mapped[list[str] | None] = mapped_column(ARRAY(Text))
    title: Mapped[str] = mapped_column(String(200))
    source_org: Mapped[str] = mapped_column(String(200))
    source_url: Mapped[str] = mapped_column(String(500))
    license_note: Mapped[str] = mapped_column(String(300))
    source_updated_on: Mapped[date] = mapped_column(Date)
    review_status: Mapped[str] = mapped_column(String(10), server_default=text("'pending'"))
    reviewed_by: Mapped[str | None] = mapped_column(String(100))
    reviewed_on: Mapped[date | None] = mapped_column(Date)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=text("now()")
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=text("now()"), server_onupdate=FetchedValue()
    )


class KnowledgeChunk(Base):
    __tablename__ = "knowledge_chunks"
    __table_args__ = (
        PrimaryKeyConstraint("id", name="pk_knowledge_chunks"),
        UniqueConstraint("document_id", "chunk_index", name="uq_knowledge_chunks_document_index"),
        ForeignKeyConstraint(
            ["document_id"],
            ["knowledge.knowledge_documents.id"],
            name="fk_knowledge_chunks_document_id",
            ondelete="CASCADE",
        ),
        {"schema": "knowledge"},
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, default=uuid7)
    document_id: Mapped[uuid.UUID] = mapped_column(Uuid)
    chunk_index: Mapped[int] = mapped_column(Integer)
    content: Mapped[str] = mapped_column(Text)
    embedding: Mapped[Any] = mapped_column(Vector(1536), nullable=False)
    embedding_model: Mapped[str] = mapped_column(String(100))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=text("now()")
    )
