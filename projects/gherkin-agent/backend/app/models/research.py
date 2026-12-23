from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    Uuid,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.text import Passage


class ResearchQuery(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "research_queries"
    __table_args__ = (
        CheckConstraint(
            "length(trim(query_text)) > 0",
            name="ck_research_queries_query_text_nonempty",
        ),
        Index("ix_research_queries_searched_at", "searched_at"),
    )

    query_text: Mapped[str] = mapped_column(Text, nullable=False)
    search_language: Mapped[str] = mapped_column(String(35), nullable=False)
    searched_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    retrieved_passages: Mapped[list[ResearchQueryPassage]] = relationship(
        back_populates="research_query",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="ResearchQueryPassage.rank",
    )


class ResearchQueryPassage(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "research_query_passages"
    __table_args__ = (
        CheckConstraint("rank > 0", name="ck_research_query_passages_rank_positive"),
        CheckConstraint(
            "retrieval_method IN ('keyword', 'semantic', 'hybrid', 'manual', 'other')",
            name="ck_research_query_passages_retrieval_method",
        ),
        UniqueConstraint(
            "research_query_id",
            "passage_id",
            name="uq_research_query_passages_query_passage",
        ),
        UniqueConstraint(
            "research_query_id",
            "rank",
            name="uq_research_query_passages_query_rank",
        ),
        Index("ix_research_query_passages_passage_id", "passage_id"),
    )

    research_query_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("research_queries.id", ondelete="CASCADE"),
        nullable=False,
    )
    passage_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("passages.id", ondelete="RESTRICT"),
        nullable=False,
    )
    rank: Mapped[int] = mapped_column(Integer, nullable=False)
    retrieval_method: Mapped[str] = mapped_column(
        String(24),
        nullable=False,
        default="keyword",
        server_default="keyword",
    )
    score: Mapped[Decimal | None] = mapped_column(Numeric(12, 8))

    research_query: Mapped[ResearchQuery] = relationship(
        back_populates="retrieved_passages",
    )
    passage: Mapped[Passage] = relationship()


class SavedQuote(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "saved_quotes"
    __table_args__ = (
        CheckConstraint(
            "length(trim(original_quotation)) > 0",
            name="ck_saved_quotes_original_quotation_nonempty",
        ),
        Index("ix_saved_quotes_passage_id", "passage_id"),
    )

    original_quotation: Mapped[str] = mapped_column(Text, nullable=False)
    passage_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("passages.id", ondelete="RESTRICT"),
        nullable=False,
    )
    user_notes: Mapped[str | None] = mapped_column(Text)
    tags: Mapped[list[str]] = mapped_column(
        JSONB,
        nullable=False,
        default=list,
        server_default=text("'[]'::jsonb"),
    )

    passage: Mapped[Passage] = relationship()
