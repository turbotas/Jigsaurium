from datetime import date, datetime
import sqlite3

from flask import current_app
from sqlalchemy import create_engine, event
from sqlalchemy import MetaData
from sqlalchemy.orm import DeclarativeBase, scoped_session, sessionmaker


NAMING_CONVENTION = {
    "ix": "ix_%(table_name)s_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=NAMING_CONVENTION)


_SQLITE_ADAPTERS_REGISTERED = False


def _adapt_sqlite_date(value: date) -> str:
    return value.isoformat()


def _adapt_sqlite_datetime(value: datetime) -> str:
    return value.isoformat(" ")


def ensure_sqlite_datetime_adapters() -> None:
    global _SQLITE_ADAPTERS_REGISTERED
    if _SQLITE_ADAPTERS_REGISTERED:
        return
    sqlite3.register_adapter(date, _adapt_sqlite_date)
    sqlite3.register_adapter(datetime, _adapt_sqlite_datetime)
    _SQLITE_ADAPTERS_REGISTERED = True


def _enable_sqlite_foreign_keys(dbapi_connection, _connection_record) -> None:
    # SQLite ignores foreign keys (ON DELETE SET NULL / CASCADE included) unless each connection
    # opts in. Turning them on makes SQLite test runs behave like MariaDB. Only the app engine gets
    # this: Alembic builds its own engine, so SQLite batch migrations are unaffected.
    cursor = dbapi_connection.cursor()
    try:
        cursor.execute("PRAGMA foreign_keys=ON")
    finally:
        cursor.close()


def init_db(app):
    is_sqlite = app.config["DATABASE_URL"].startswith("sqlite")
    if is_sqlite:
        ensure_sqlite_datetime_adapters()
    engine = create_engine(app.config["DATABASE_URL"], pool_pre_ping=True)
    if is_sqlite:
        event.listen(engine, "connect", _enable_sqlite_foreign_keys)
    session_factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    session = scoped_session(session_factory)

    app.extensions["sqlalchemy_engine"] = engine
    app.extensions["sqlalchemy_session"] = session

    @app.teardown_appcontext
    def shutdown_session(_exception=None):
        session.remove()


def get_engine(app=None):
    app = app or current_app
    return app.extensions["sqlalchemy_engine"]


def get_session(app=None):
    app = app or current_app
    return app.extensions["sqlalchemy_session"]
