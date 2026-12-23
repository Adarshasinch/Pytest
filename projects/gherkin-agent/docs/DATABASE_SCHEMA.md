# Jnanakosha Database Schema

The schema is implemented with SQLAlchemy 2.x declarative models in
`backend/app/models/` and versioned with Alembic. UUID primary keys and
PostgreSQL `UTF-8` text columns support durable identifiers and Kannada/English
content. Source quotations are stored separately from normalized search text;
normalization never replaces the original passage.

## Entities

| Entity | Purpose |
| --- | --- |
| `authors` | Author name, alternate names, biography, and language. |
| `sources` | Publication source, website, organisation, type, and trust status. |
| `documents` | Work-level metadata, source, language, rights, and approval state. |
| `document_authors` | Many-to-many links between works and their authors. |
| `editions` | Edition-specific publisher, year, ISBN, and page count. |
| `document_files` | Imported local file metadata, SHA-256 checksum, and size. |
| `pages` | Edition page number, extracted text, OCR metadata, and processing state. |
| `passages` | Original paragraph, normalized search text, language, offsets, and optional vector. |
| `research_queries` | Query text, language, and search timestamp. |
| `research_query_passages` | Retrieved passages with rank, method, and optional score. |
| `saved_quotes` | User-saved quotation, passage provenance, notes, and tags. |
| `writing_projects` | Writing project title, description, and status. |
| `chapters` | Ordered chapter content within a writing project. |
| `chapter_references` | Passage citations and reference notes in a chapter. |

## Relationships

```mermaid
erDiagram
    SOURCES ||--o{ DOCUMENTS : provides
    DOCUMENTS ||--o{ EDITIONS : has
    AUTHORS }o--o{ DOCUMENTS : authors
    EDITIONS ||--o{ DOCUMENT_FILES : contains
    EDITIONS ||--o{ PAGES : paginates
    PAGES ||--o{ PASSAGES : contains
    RESEARCH_QUERIES ||--o{ RESEARCH_QUERY_PASSAGES : retrieves
    PASSAGES ||--o{ RESEARCH_QUERY_PASSAGES : appears_in
    PASSAGES ||--o{ SAVED_QUOTES : cited_by
    WRITING_PROJECTS ||--o{ CHAPTERS : contains
    CHAPTERS ||--o{ CHAPTER_REFERENCES : cites
    PASSAGES ||--o{ CHAPTER_REFERENCES : referenced_by
```

Documents may have multiple authors and multiple editions. Files and pages
belong to an edition, and passages belong to a page so each quotation remains
traceable to its source page. Research results and chapter references point to
passage records rather than copied search results.

## Index strategy

- Primary keys and unique constraints index UUID identifiers, ISBNs, file
  checksums, storage paths, page/paragraph positions, and relationship pairs.
- Foreign-key indexes support document, edition, page, passage, project, and
  quote lookups.
- Language, approval status, source name, project status, and search timestamps
  have indexes for common filters and recent-activity views.
- A PostgreSQL GIN expression index on
  `to_tsvector('simple', normalized_search_text)` supports language-neutral
  token search without claiming stemming or cross-language semantic search.
- Passages have a nullable, dimension-unspecified pgvector `embedding` column.
  No vector values, model, dimension, or ANN index are assumed. Choose an
  embedding model and vector dimensions before creating a dimension-specific
  index.

## Data integrity and provenance

- Every document requires a source. Document source deletion is restricted
  while documents reference it.
- Every edition belongs to a document. Optional ISBNs are unique when present;
  one work can have multiple editions.
- A SHA-256 checksum is globally unique across imported files, preventing the
  same file from being imported twice. Checksums must be 64 lowercase hex
  characters.
- Page numbers and paragraph numbers are positive and unique within their
  edition or page. Passage character offsets are zero-based, end-exclusive
  offsets into the page's extracted text.
- Approval, copyright, source trust, OCR, processing, embedding, project, and
  retrieval states are constrained to documented values by database checks.
- `passages.original_text` is the source quotation text. Search normalization
  is stored in the separate nullable `normalized_search_text` field. Embeddings
  are nullable and must be explicitly supplied; completed embedding status
  requires a vector.
- Quotes and writing references require an existing passage. Passage deletion
  is restricted while a saved quote, research result, or chapter reference
  depends on it.
- Author alternate names and quote tags use PostgreSQL JSONB arrays to retain
  Unicode text.

## Migrations

From the project root, activate the virtual environment and apply migrations:

```sh
source .venv/bin/activate
PYTHONPATH=backend alembic current
PYTHONPATH=backend alembic upgrade head
```

Create a migration after changing models:

```sh
PYTHONPATH=backend alembic revision --autogenerate -m "describe schema change"
```

Review generated migrations before applying them. The initial migration enables
pgvector if it is not already enabled. The extension is intentionally retained
when the schema is downgraded.

Downgrades can drop tables and user data. Verify downgrade behavior only in a
separate test database, never against a database containing research material.
The model tests require `POSTGRES_DB=jnanakosha_test`, use transaction rollback,
and refuse to run against any other database:

```sh
docker compose exec -T db createdb -U jnanakosha -O jnanakosha jnanakosha_test
POSTGRES_DB=jnanakosha_test PYTHONPATH=backend alembic upgrade head
POSTGRES_DB=jnanakosha_test PYTHONPATH=backend pytest
```

Do not delete or recreate a database to resolve migration problems. Back up
important data before applying production migrations.
