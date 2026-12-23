from __future__ import annotations

from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.text import Passage


class WritingProject(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "writing_projects"
    __table_args__ = (
        CheckConstraint(
            "length(trim(title)) > 0",
            name="ck_writing_projects_title_nonempty",
        ),
        CheckConstraint(
            "status IN ('planning', 'active', 'paused', 'completed', 'archived')",
            name="ck_writing_projects_status",
        ),
        Index("ix_writing_projects_status", "status"),
    )

    title: Mapped[str] = mapped_column(String(500), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(
        String(24),
        nullable=False,
        default="planning",
        server_default="planning",
    )

    chapters: Mapped[list[Chapter]] = relationship(
        back_populates="writing_project",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="Chapter.position",
    )


class Chapter(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "chapters"
    __table_args__ = (
        CheckConstraint("position > 0", name="ck_chapters_position_positive"),
        CheckConstraint(
            "length(trim(title)) > 0",
            name="ck_chapters_title_nonempty",
        ),
        UniqueConstraint(
            "writing_project_id",
            "position",
            name="uq_chapters_project_position",
        ),
        Index("ix_chapters_writing_project_id", "writing_project_id"),
    )

    writing_project_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("writing_projects.id", ondelete="CASCADE"),
        nullable=False,
    )
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    content: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        default="",
        server_default="",
    )
    position: Mapped[int] = mapped_column(Integer, nullable=False)

    writing_project: Mapped[WritingProject] = relationship(back_populates="chapters")
    references: Mapped[list[ChapterReference]] = relationship(
        back_populates="chapter",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class ChapterReference(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "chapter_references"
    __table_args__ = (
        UniqueConstraint(
            "chapter_id",
            "passage_id",
            name="uq_chapter_references_chapter_passage",
        ),
        Index("ix_chapter_references_passage_id", "passage_id"),
    )

    chapter_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("chapters.id", ondelete="CASCADE"),
        nullable=False,
    )
    passage_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("passages.id", ondelete="RESTRICT"),
        nullable=False,
    )
    reference_notes: Mapped[str | None] = mapped_column(Text)

    chapter: Mapped[Chapter] = relationship(back_populates="references")
    passage: Mapped[Passage] = relationship()
