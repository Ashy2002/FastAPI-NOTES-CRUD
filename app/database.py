from collections.abc import Iterator

from sqlalchemy.engine import Engine
from sqlmodel import Session, SQLModel, create_engine

from app.config import get_settings


def make_engine(url: str, echo: bool = False) -> Engine:
    # SQLite needs this flag because FastAPI may use the connection from another thread.
    connect_args = {"check_same_thread": False} if url.startswith("sqlite") else {}
    return create_engine(url, echo=echo, connect_args=connect_args)


settings = get_settings()
engine = make_engine(settings.database_url, settings.sql_echo)


def init_db(db_engine: Engine = engine) -> None:
    SQLModel.metadata.create_all(db_engine)


def get_session() -> Iterator[Session]:
    """FastAPI dependency: one database session per request."""
    with Session(engine) as session:
        yield session
