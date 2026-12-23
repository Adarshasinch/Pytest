from __future__ import annotations

from datetime import datetime
from uuid import UUID
from typing import TYPE_CHECKING

from sqlalchemy import (
    CheckConstraint,
    Column,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Table,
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
    from app.models.text import Page


document_authors = Table(
    "document_authors",
    Base.metadata,
    Column(
        "document_id",
        Uuid(as_uuid=True),
        ForeignKey("documents.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    Column(
        "author_id",
        Uuid(as_uuid=True),
        ForeignKey("authors.id", ondelete="CASCADE"),
        primary_key=True,
    ),
)


class Author(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "authors"
    __table_args__ = (
        CheckConstraint("length(trim(name)) > 0", name="ck_authors_name_nonempty"),
        Index("ix_authors_name", "name"),
    )

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    alternate_names: Mapped[list[str]] = mapped_column(
        JSONB,
        nullable=False,
        default=list,
        server_default=text("'[]'::jsonb"),
    )
    biography: Mapped[str | None] = mapped_column(Text)
    language: Mapped[str | None] = mapped_column(String(35))

    documents: Mapped[list[Document]] = relationship(
        secondary=document_authors,
        back_populates="authors",
    )


class Source(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "sources"
    __table_args__ = (
        CheckConstraint(
            "source_type IN ('archive', 'library', 'publisher', 'repository', "
            "'portal', 'other')",
            name="ck_sources_source_type",
        ),
        CheckConstraint(
            "trust_status IN ('unreviewed', 'reviewed', 'trusted', "
            "'restricted', 'blocked')",
            name="ck_sources_trust_status",
        ),
        CheckConstraint("length(trim(name)) > 0", name="ck_sources_name_nonempty"),
        UniqueConstraint("name", name="uq_sources_name"),
    )

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    website_url: Mapped[str | None] = mapped_column(String(2048))
    organisation: Mapped[str | None] = mapped_column(String(255))
    source_type: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        default="other",
        server_default="other",
    )
    trust_status: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        default="unreviewed",
        server_default="unreviewed",
    )

    documents: Mapped[list[Document]] = relationship(back_populates="source")


class Document(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "documents"
    __table_args__ = (
        CheckConstraint("length(trim(title)) > 0", name="ck_documents_title_nonempty"),
        CheckConstraint(
            "copyright_status IN ('unknown', 'public_domain', 'in_copyright', "
            "'creative_commons', 'permission_granted')",
            name="ck_documents_copyright_status",
        ),
        CheckConstraint(
            "approval_status IN ('pending', 'approved', 'rejected')",
            name="ck_documents_approval_status",
        ),
        Index("ix_documents_language", "language"),
        Index("ix_documents_source_id", "source_id"),
        Index("ix_documents_approval_status", "approval_status"),
    )

    title: Mapped[str] = mapped_column(String(500), nullable=False)
    original_title: Mapped[str | None] = mapped_column(String(500))
    description: Mapped[str | None] = mapped_column(Text)
    subject: Mapped[str | None] = mapped_column(String(500))
    language: Mapped[str] = mapped_column(String(35), nullable=False)
    source_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("sources.id", ondelete="RESTRICT"),
        nullable=False,
    )
    copyright_status: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        default="unknown",
        server_default="unknown",
    )
    licence_information: Mapped[str | None] = mapped_column(Text)
    approval_status: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        default="pending",
        server_default="pending",
    )

    source: Mapped[Source] = relationship(back_populates="documents")
    authors: Mapped[list[Author]] = relationship(
        secondary=document_authors,
        back_populates="documents",
    )
    editions: Mapped[list[Edition]] = relationship(
        back_populates="document",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class Edition(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "editions"
    __table_args__ = (
        CheckConstraint(
            "edition_number IS NULL OR edition_number > 0",
            name="ck_editions_edition_number_positive",
        ),
        CheckConstraint(
            "publication_year IS NULL OR publication_year BETWEEN 1000 AND 2100",
            name="ck_editions_publication_year_range",
        ),
        CheckConstraint(
            "total_pages IS NULL OR total_pages > 0",
            name="ck_editions_total_pages_positive",
        ),
        CheckConstraint(
            "isbn IS NULL OR length(trim(isbn)) > 0",
            name="ck_editions_isbn_nonempty",
        ),
        UniqueConstraint("isbn", name="uq_editions_isbn"),
        Index("ix_editions_document_id", "document_id"),
    )

    document_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("documents.id", ondelete="CASCADE"),
        nullable=False,
    )
    publisher: Mapped[str | None] = mapped_column(String(255))
    publication_year: Mapped[int | None] = mapped_column(Integer)
    edition_number: Mapped[int | None] = mapped_column(Integer)
    isbn: Mapped[str | None] = mapped_column(String(32))
    total_pages: Mapped[int | None] = mapped_column(Integer)

    document: Mapped[Document] = relationship(back_populates="editions")
    files: Mapped[list[DocumentFile]] = relationship(
        back_populates="edition",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    pages: Mapped[list[Page]] = relationship(
        back_populates="edition",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="Page.page_number",
    )


class DocumentFile(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "document_files"
    __table_args__ = (
        CheckConstraint(
            "file_format IN ('pdf', 'epub')",
            name="ck_document_files_file_format",
        ),
        CheckConstraint(
            "checksum_sha256 ~ '^[0-9a-f]{64}$'",
            name="ck_document_files_checksum_sha256",
        ),
        CheckConstraint(
            "file_size_bytes > 0",
            name="ck_document_files_file_size_positive",
        ),
        CheckConstraint(
            "length(trim(original_filename)) > 0",
            name="ck_document_files_filename_nonempty",
        ),
        UniqueConstraint("checksum_sha256", name="uq_document_files_checksum_sha256"),
        UniqueConstraint("local_storage_path", name="uq_document_files_storage_path"),
        Index("ix_document_files_edition_id", "edition_id"),
    )

    edition_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("editions.id", ondelete="CASCADE"),
        nullable=False,
    )
    original_filename: Mapped[str] = mapped_column(String(512), nullable=False)
    file_format: Mapped[str] = mapped_column(String(16), nullable=False)
    local_storage_path: Mapped[str] = mapped_column(String(2048), nullable=False)
    checksum_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    imported_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    edition: Mapped[Edition] = relationship(back_populates="files")
