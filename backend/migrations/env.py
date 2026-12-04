"""Alembic runtime configuration using application database settings."""

from alembic import context
from sqlalchemy import create_engine

from app.core.config import get_settings
from app.db.models import Base

settings = get_settings()
database_url = settings.database_url
if database_url is None:
    if settings.app_env == "production":
        raise RuntimeError("Production migrations require a MySQL DATABASE_URL.")
    sqlite_path = settings.sqlite_fallback_path.resolve()
    sqlite_path.parent.mkdir(parents=True, exist_ok=True)
    database_url = f"sqlite:///{sqlite_path.as_posix()}"

if context.is_offline_mode():
    context.configure(url=database_url, target_metadata=Base.metadata, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()
else:
    engine = create_engine(database_url)
    with engine.connect() as connection:
        context.configure(connection=connection, target_metadata=Base.metadata)
        with context.begin_transaction():
            context.run_migrations()
    engine.dispose()
