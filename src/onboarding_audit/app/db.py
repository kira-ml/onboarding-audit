"""Database engine and session lifecycle."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager

from alembic.config import Config as AlembicConfig
from alembic.script import ScriptDirectory
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker

from .config import ROOT, auto_create_schema, database_url, ensure_dirs
from .models import Base

_engine: Engine | None = None
_session_factory: sessionmaker[Session] | None = None


def _build_engine(url: str) -> Engine:
    kwargs: dict = {"pool_pre_ping": True, "future": True}
    if not url.startswith("sqlite"):
        kwargs.update(pool_size=5, max_overflow=10)
    return create_engine(url, **kwargs)


def get_engine() -> Engine:
    global _engine
    if _engine is None:
        _engine = _build_engine(database_url())
    return _engine


def get_session_factory() -> sessionmaker[Session]:
    global _session_factory
    if _session_factory is None:
        _session_factory = sessionmaker(
            bind=get_engine(), autoflush=False, expire_on_commit=False
        )
    return _session_factory


def create_schema(engine: Engine | None = None) -> None:
    Base.metadata.create_all(engine or get_engine())


def _alembic_head() -> str:
    config = AlembicConfig(str(ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(ROOT / "migrations"))
    head = ScriptDirectory.from_config(config).get_current_head()
    if not head:
        raise RuntimeError("no Alembic head revision found")
    return head


def init_db() -> None:
    ensure_dirs()
    if auto_create_schema():
        create_schema()
        return
    with get_engine().connect() as conn:
        present = conn.execute(
            text("select to_regclass('public.evaluation_runs') is not null")
        ).scalar_one()
        actual = None
        if present:
            try:
                actual = conn.execute(
                    text("select version_num from alembic_version")
                ).scalar_one_or_none()
            except SQLAlchemyError:
                actual = None
    if not present:
        raise RuntimeError(
            "Database schema is missing. Run `alembic upgrade head` before starting "
            "the API."
        )
    expected = _alembic_head()
    if actual != expected:
        raise RuntimeError(
            f"Database schema is at {actual!r}, expected {expected!r}. "
            "Run `alembic upgrade head`."
        )


@contextmanager
def session_scope() -> Iterator[Session]:
    session = get_session_factory()()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def reset_engine() -> None:
    """Test helper: drop cached engine/session factory after env changes."""
    global _engine, _session_factory
    if _engine is not None:
        _engine.dispose()
    _engine = None
    _session_factory = None
