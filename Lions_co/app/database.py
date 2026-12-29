from __future__ import annotations

from collections.abc import Generator
from functools import lru_cache
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import get_settings


class Base(DeclarativeBase):
    """Base declarative class for ORM models."""


def _ensure_sqlite_parent_exists(database_url: str) -> None:
    if not database_url.startswith("sqlite:///"):
        return

    relative_path = database_url.removeprefix("sqlite:///")
    if relative_path == ":memory:":
        return

    db_path = Path(relative_path).expanduser()
    db_path.parent.mkdir(parents=True, exist_ok=True)


@lru_cache
def get_engine(database_url: str | None = None) -> Engine:
    settings = get_settings()
    target_url = database_url or settings.database_url
    _ensure_sqlite_parent_exists(target_url)

    connect_args: dict[str, object] = {}
    if target_url.startswith("sqlite"):
        connect_args["check_same_thread"] = False

    return create_engine(
        target_url,
        connect_args=connect_args,
        pool_pre_ping=True,
    )


@lru_cache
def get_session_factory(database_url: str | None = None) -> sessionmaker[Session]:
    return sessionmaker(
        bind=get_engine(database_url),
        autoflush=False,
        autocommit=False,
        expire_on_commit=False,
        class_=Session,
    )


def get_db() -> Generator[Session, None, None]:
    session = get_session_factory()()
    try:
        yield session
    finally:
        session.close()


def reset_database_state() -> None:
    get_engine.cache_clear()
    get_session_factory.cache_clear()
