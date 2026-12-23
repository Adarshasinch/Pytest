from __future__ import annotations

from decimal import Decimal
from typing import TYPE_CHECKING
from uuid import UUID

from pgvector.sqlalchemy import Vector
from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    Uuid,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.catalog import Edition


class Page(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "pages"
    __table_args__ = (
        CheckConstraint("page_number > 0", name="ck_pages_page_number_positive"),
        CheckConstraint(
            "ocr_status IN ('not_required', 'pending', 'completed', "
            "'failed', 'requires_ocr')",
            name="ck_pages_ocr_status",
        ),
        CheckConstraint(
            "processing_status IN ('pending', 'completed', 'failed', "
            "'partial', 'requires_ocr')",
            name="ck_pages_processing_status",
        ),
        CheckConstraint(
            "ocr_confidence IS NULL OR ocr_confidence BETWEEN 0 AND 1",
            name="ck_pages_ocr_confidence_range",
        ),
        UniqueConstraint("edition_id", "page_number", name="uq_pages_edition_page"),
        Index("ix_pages_edition_id", "edition_id"),
    )

    edition_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("editions.id", ondelete="CASCADE"),
        nullable=False,
    )
    page_number: Mapped[int] = mapped_column(Integer, nullable=False)
    extracted_text: Mapped[str | None] = mapped_column(Text)
    ocr_status: Mapped[str] = mapped_column(
        String(24),
        nullable=False,
        default="not_required",
        server_default="not_required",
    )
    ocr_confidence: Mapped[Decimal | None] = mapped_column(Numeric(5, 4))
    processing_status: Mapped[str] = mapped_column(
        String(24),
        nullable=False,
        default="pending",
        server_default="pending",
    )

    edition: Mapped[Edition] = relationship(back_populates="pages")
    passages: Mapped[list[Passage]] = relationship(
        back_populates="page",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="Passage.paragraph_number",
    )


class Passage(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "passages"
    __table_args__ = (
        CheckConstraint(
            "length(trim(original_text)) > 0",
            name="ck_passages_original_text_nonempty",
        ),
        CheckConstraint(
            "paragraph_number > 0",
            name="ck_passages_paragraph_number_positive",
        ),
        CheckConstraint(
            "character_start >= 0 AND character_end > character_start",
            name="ck_passages_character_offsets",
        ),
        CheckConstraint(
            "embedding_status IN ('not_requested', 'pending', 'completed', 'failed')",
            name="ck_passages_embedding_status",
        ),
        CheckConstraint(
            "embedding_status != 'completed' OR embedding IS NOT NULL",
            name="ck_passages_completed_embedding_present",
        ),
        UniqueConstraint("page_id", "paragraph_number", name="uq_passages_page_paragraph"),
        Index("ix_passages_page_id", "page_id"),
        Index("ix_passages_language", "language"),
        Index(
            "ix_passages_normalized_search_text_fts",
            text("to_tsvector('simple', normalized_search_text)"),
            postgresql_using="gin",
        ),
    )

    page_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("pages.id", ondelete="CASCADE"),
        nullable=False,
    )
    original_text: Mapped[str] = mapped_column(Text, nullable=False)
    normalized_search_text: Mapped[str | None] = mapped_column(Text)
    language: Mapped[str] = mapped_column(String(35), nullable=False)
    paragraph_number: Mapped[int] = mapped_column(Integer, nullable=False)
    character_start: Mapped[int] = mapped_column(Integer, nullable=False)
    character_end: Mapped[int] = mapped_column(Integer, nullable=False)
    embedding: Mapped[list[float] | None] = mapped_column(Vector(), nullable=True)
    embedding_status: Mapped[str] = mapped_column(
        String(24),
        nullable=False,
        default="not_requested",
        server_default="not_requested",
    )

    page: Mapped[Page] = relationship(back_populates="passages")
