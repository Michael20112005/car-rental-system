from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from sqlite3 import LEGACY_TRANSACTION_CONTROL

from sqlalchemy import URL, create_engine, event
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import NullPool

from .mappings import mapper_registry


class Database:
    def __init__(self, path: Path):
        self.path = path
        self.engine = create_engine(
            URL.create("sqlite+pysqlite", database=str(path)),
            connect_args={"autocommit": LEGACY_TRANSACTION_CONTROL},
            poolclass=NullPool,
            hide_parameters=True,
        )
        event.listen(self.engine, "connect", configure_connection)
        event.listen(self.engine, "begin", begin_transaction)
        self._sessions = sessionmaker(self.engine)

    def initialize(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.engine.execution_options(sqlite_begin_immediate=True).begin() as connection:
            mapper_registry.metadata.create_all(connection)

    @contextmanager
    def transaction(self, *, immediate: bool = False) -> Iterator[Session]:
        with self._sessions.begin() as session:
            if immediate:
                session.connection(execution_options={"sqlite_begin_immediate": True})
            yield session


def configure_connection(connection, _record):
    # SQLAlchemy's begin event is responsible for starting SQLite transactions.
    connection.isolation_level = None
    connection.create_function("casefold", 1, str.casefold, deterministic=True)
    cursor = connection.cursor()
    try:
        cursor.execute("PRAGMA foreign_keys = ON")
        cursor.execute("PRAGMA busy_timeout = 5000")
    finally:
        cursor.close()


def begin_transaction(connection):
    statement = "BEGIN IMMEDIATE" if connection.get_execution_options().get("sqlite_begin_immediate") else "BEGIN"
    connection.exec_driver_sql(statement)
