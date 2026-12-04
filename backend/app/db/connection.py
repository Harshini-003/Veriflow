"""Database connection manager for MySQL and explicitly local SQLite."""

from __future__ import annotations

import logging
from typing import Generator
from sqlalchemy import Engine, create_engine, event, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings
from app.db.models import Base

logger = logging.getLogger(__name__)

_engine: Engine | None = None
_SessionLocal: sessionmaker[Session] | None = None
_active_backend: str = "uninitialized"


def _create_sqlite_engine(sqlite_url: str) -> Engine:
    engine = create_engine(sqlite_url, connect_args={"check_same_thread": False})

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(connection, _record) -> None:
        connection.execute("PRAGMA foreign_keys=ON")

    return engine


def init_engine(force_url: str | None = None) -> Engine:
    """Open the configured database and fail startup if it is unavailable."""
    global _engine, _SessionLocal, _active_backend

    if _engine is not None and force_url is None:
        return _engine

    settings = get_settings()
    settings.ensure_directories()
    target_url = force_url or settings.database_url

    if target_url is None and settings.app_env != "production":
        sqlite_path = settings.sqlite_fallback_path.resolve()
        sqlite_path.parent.mkdir(parents=True, exist_ok=True)
        target_url = f"sqlite:///{sqlite_path.as_posix()}"
    if target_url is None:
        raise RuntimeError("Production requires a MySQL DATABASE_URL.")
    backend = make_url(target_url).get_backend_name()
    if backend not in {"mysql", "sqlite"} or (settings.app_env == "production" and backend != "mysql"):
        raise RuntimeError("Use MySQL in production or SQLite for local execution.")
    engine = (_create_sqlite_engine(target_url) if backend == "sqlite" else
              create_engine(target_url, pool_pre_ping=True, connect_args={"connect_timeout": 5}))
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        if settings.app_env != "production":
            Base.metadata.create_all(bind=engine)
    except Exception as exc:
        engine.dispose()
        raise RuntimeError(f"{backend} connection or schema initialization failed ({type(exc).__name__}).") from None
    _SessionLocal = sessionmaker(autoflush=False, bind=engine)
    _engine = engine
    _active_backend = backend
    logger.info("Database ready: %s", backend)
    return engine


def get_session_local() -> sessionmaker[Session]:
    if _SessionLocal is None:
        init_engine()
    assert _SessionLocal is not None
    return _SessionLocal


def get_active_backend() -> str:
    if _engine is None:
        init_engine()
    return _active_backend


def get_db() -> Generator[Session, None, None]:
    db = get_session_local()()
    try:
        yield db
    finally:
        db.close()


def reset_engine_for_testing(sqlite_url: str) -> Engine:
    """Rebind database engine to an isolated temporary SQLite DB for pytest."""
    global _engine, _SessionLocal, _active_backend
    if _engine is not None:
        _engine.dispose()
    _engine = None
    _SessionLocal = None
    _active_backend = "uninitialized"
    return init_engine(force_url=sqlite_url)
