import uuid

import pytest
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.session import engine


@pytest.fixture(scope="session")
def db_engine():
    settings = get_settings()
    if settings.postgres_db != "jnanakosha_test":
        raise RuntimeError(
            "Tests require POSTGRES_DB=jnanakosha_test; refusing to use "
            f"database {settings.postgres_db!r}."
        )

    with engine.connect() as connection:
        if connection.scalar(text("SELECT to_regclass('public.alembic_version')")) is None:
            raise RuntimeError("Run Alembic migrations on jnanakosha_test before testing.")
        if connection.scalar(text("SELECT extname FROM pg_extension WHERE extname='vector'")) is None:
            raise RuntimeError("The pgvector extension is not enabled in the test database.")

    yield engine
    engine.dispose()


@pytest.fixture
def session(db_engine):
    connection = db_engine.connect()
    transaction = connection.begin()
    db_session = Session(
        bind=connection,
        join_transaction_mode="create_savepoint",
        expire_on_commit=False,
    )
    try:
        yield db_session
    finally:
        db_session.close()
        transaction.rollback()
        connection.close()


@pytest.fixture
def source_factory(session):
    from app.models import Source

    def create_source(**overrides):
        values = {
            "name": f"Test source {uuid.uuid4()}",
            "source_type": "library",
            "trust_status": "trusted",
        }
        values.update(overrides)
        source = Source(**values)
        session.add(source)
        session.flush()
        return source

    return create_source


@pytest.fixture
def document_factory(session, source_factory):
    from app.models import Document

    def create_document(source=None, **overrides):
        values = {
            "title": "Test document",
            "language": "en",
            "source": source or source_factory(),
        }
        values.update(overrides)
        document = Document(**values)
        session.add(document)
        session.flush()
        return document

    return create_document


@pytest.fixture
def edition_factory(session, document_factory):
    from app.models import Edition

    def create_edition(document=None, **overrides):
        values = {"document": document or document_factory()}
        values.update(overrides)
        edition = Edition(**values)
        session.add(edition)
        session.flush()
        return edition

    return create_edition


@pytest.fixture
def page_factory(session, edition_factory):
    from app.models import Page

    def create_page(edition=None, **overrides):
        values = {
            "edition": edition or edition_factory(),
            "page_number": 1,
            "extracted_text": "A sample source page.",
            "processing_status": "completed",
        }
        values.update(overrides)
        page = Page(**values)
        session.add(page)
        session.flush()
        return page

    return create_page


@pytest.fixture
def passage_factory(session, page_factory):
    from app.models import Passage

    def create_passage(page=None, **overrides):
        values = {
            "page": page or page_factory(),
            "original_text": "A sample source paragraph.",
            "normalized_search_text": "a sample source paragraph",
            "language": "en",
            "paragraph_number": 1,
            "character_start": 0,
            "character_end": len("A sample source paragraph."),
        }
        values.update(overrides)
        passage = Passage(**values)
        session.add(passage)
        session.flush()
        return passage

    return create_passage
