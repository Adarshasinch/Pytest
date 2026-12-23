from typing import Any

from pgvector.psycopg import register_vector
from psycopg import Connection as PsycopgConnection
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

from app.core.config import get_settings


engine = create_engine(
    get_settings().database_url,
    pool_pre_ping=True,
)


@event.listens_for(engine, "connect")
def register_pgvector(
    dbapi_connection: PsycopgConnection[Any],
    _: object,
) -> None:
    register_vector(dbapi_connection)


SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
