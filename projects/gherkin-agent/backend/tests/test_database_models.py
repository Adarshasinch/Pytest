import uuid

import pytest
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError

from app.models import (
    Author,
    Document,
    DocumentFile,
    Page,
    Passage,
    ResearchQuery,
    ResearchQueryPassage,
    SavedQuote,
)


def test_database_connectivity(session):
    assert session.scalar(text("SELECT 1")) == 1


def test_author_creation(session):
    author = Author(
        name="Kuvempu",
        alternate_names=["K. V. Puttappa"],
        language="kn",
    )
    session.add(author)
    session.flush()

    saved_author = session.get(Author, author.id)
    assert saved_author is not None
    assert saved_author.alternate_names == ["K. V. Puttappa"]


def test_document_creation(session, source_factory, document_factory):
    source = source_factory()
    document = document_factory(source=source, approval_status="approved")

    saved_document = session.get(Document, document.id)
    assert saved_document is not None
    assert saved_document.source_id == source.id
    assert saved_document.approval_status == "approved"
    assert saved_document.copyright_status == "unknown"


def test_document_supports_multiple_editions(
    session,
    document_factory,
    edition_factory,
):
    document = document_factory()
    first = edition_factory(document=document, edition_number=1, isbn="9780000000001")
    second = edition_factory(document=document, edition_number=2, isbn="9780000000002")

    assert {edition.id for edition in document.editions} == {first.id, second.id}


def test_page_creation_and_numbering(
    session,
    edition_factory,
    page_factory,
):
    edition = edition_factory(total_pages=12)
    page = page_factory(edition=edition, page_number=4)

    assert page.edition_id == edition.id
    assert page.page_number == 4
    assert page.processing_status == "completed"


def test_kannada_unicode_persists_without_loss(
    session,
    page_factory,
    passage_factory,
):
    original = "ಕನ್ನಡ ಸಾಹಿತ್ಯ ಮತ್ತು ಸಂಶೋಧನೆ"
    page = page_factory(extracted_text=original)
    passage = passage_factory(
        page=page,
        original_text=original,
        normalized_search_text="ಕನ್ನಡ ಸಾಹಿತ್ಯ ಸಂಶೋಧನೆ",
        language="kn",
        character_end=len(original),
    )
    session.expire_all()

    saved_passage = session.get(Passage, passage.id)
    assert saved_passage is not None
    assert saved_passage.original_text == original
    assert saved_passage.normalized_search_text == "ಕನ್ನಡ ಸಾಹಿತ್ಯ ಸಂಶೋಧನೆ"


def test_passage_retrieval_preserves_page_provenance(
    session,
    edition_factory,
    page_factory,
    passage_factory,
):
    edition = edition_factory()
    page = page_factory(edition=edition, page_number=7)
    passage = passage_factory(page=page)

    result = session.scalar(
        select(Passage)
        .join(Page)
        .where(Page.edition_id == edition.id, Page.page_number == 7)
    )

    assert result is not None
    assert result.id == passage.id
    assert result.page.page_number == 7
    assert result.page.edition_id == edition.id


def test_document_requires_a_valid_source(session):
    document = Document(
        title="Invalid source reference",
        language="en",
        source_id=uuid.uuid4(),
    )

    with pytest.raises(IntegrityError):
        with session.begin_nested():
            session.add(document)
            session.flush()


def test_duplicate_file_checksum_is_rejected(
    session,
    edition_factory,
):
    edition = edition_factory()
    file_record = DocumentFile(
        edition=edition,
        original_filename="source.pdf",
        file_format="pdf",
        local_storage_path="library/one/source.pdf",
        checksum_sha256="a" * 64,
        file_size_bytes=100,
    )
    session.add(file_record)
    session.flush()

    duplicate = DocumentFile(
        edition_id=edition.id,
        original_filename="duplicate.pdf",
        file_format="pdf",
        local_storage_path="library/two/duplicate.pdf",
        checksum_sha256="a" * 64,
        file_size_bytes=100,
    )
    with pytest.raises(IntegrityError):
        with session.begin_nested():
            session.add(duplicate)
            session.flush()


def test_saved_quote_retains_passage_relationship(
    session,
    passage_factory,
):
    passage = passage_factory(
        original_text="Exact source quotation.",
        normalized_search_text="exact source quotation",
        character_end=len("Exact source quotation."),
    )
    quote = SavedQuote(
        original_quotation="Exact source quotation.",
        passage=passage,
        user_notes="Use in chapter draft.",
        tags=["history", "source"],
    )
    session.add(quote)
    session.flush()
    session.expire_all()

    saved_quote = session.get(SavedQuote, quote.id)
    assert saved_quote is not None
    assert saved_quote.passage_id == passage.id
    assert saved_quote.passage.original_text == "Exact source quotation."
    assert saved_quote.tags == ["history", "source"]


def test_research_query_records_retrieved_passages(
    session,
    passage_factory,
):
    passage = passage_factory()
    query = ResearchQuery(query_text="sample source", search_language="en")
    query.retrieved_passages.append(
        ResearchQueryPassage(passage=passage, rank=1, retrieval_method="keyword")
    )
    session.add(query)
    session.flush()
    session.expire_all()

    saved_query = session.get(ResearchQuery, query.id)
    assert saved_query is not None
    assert saved_query.retrieved_passages[0].passage_id == passage.id
