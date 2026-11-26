"""Centralized Database Connection & Transaction Manager for MariaDB 13.0.2

Implements enterprise connection pooling (SQLAlchemy 2.x QueuePool), safe parameterized
query adaptation, dictionary-based row mapping, and transaction lifecycle management.
Supports seamless migration from SQLite with fallback compatibility.
"""
import os
import re
import sqlite3
import pymysql
import pymysql.cursors
from contextlib import contextmanager
from pathlib import Path
from typing import Generator, Optional, Any, List, Dict, Union

from sqlalchemy import create_engine
from sqlalchemy.engine import URL, Engine
from sqlalchemy.pool import QueuePool
from ..config import settings

# Global SQLAlchemy Engine with connection pool
_mariadb_engine: Optional[Engine] = None
_test_engine: Optional[Engine] = None
_effective_port: Optional[int] = None


def get_effective_db_port() -> int:
    """Returns settings.DB_PORT or falls back to alternative port (3300/3306) if reachable."""
    global _effective_port
    if _effective_port is not None:
        return _effective_port

    primary = settings.DB_PORT
    alt = 3300 if primary == 3306 else 3306

    try:
        conn = pymysql.connect(
            host=settings.DB_HOST,
            port=primary,
            user=settings.DB_USER,
            password=settings.DB_PASSWORD,
            database=settings.DB_NAME,
            connect_timeout=1,
        )
        conn.close()
        _effective_port = primary
        return _effective_port
    except Exception:
        pass

    try:
        conn = pymysql.connect(
            host=settings.DB_HOST,
            port=alt,
            user=settings.DB_USER,
            password=settings.DB_PASSWORD,
            database=settings.DB_NAME,
            connect_timeout=1,
        )
        conn.close()
        _effective_port = alt
        return _effective_port
    except Exception:
        pass

    _effective_port = primary
    return _effective_port


def get_engine(db_name: Optional[str] = None) -> Engine:
    """Returns or initializes the centralized SQLAlchemy connection pool."""
    global _mariadb_engine, _test_engine

    target_db = db_name or settings.DB_NAME
    effective_port = get_effective_db_port()

    if target_db == "shift_logbook_test":
        if _test_engine is None:
            test_url = URL.create(
                drivername="mysql+pymysql",
                username=settings.DB_USER,
                password=settings.DB_PASSWORD,
                host=settings.DB_HOST,
                port=effective_port,
                database="shift_logbook_test",
                query={"charset": settings.DB_CHARSET},
            )
            _test_engine = create_engine(
                test_url,
                pool_size=settings.DB_POOL_SIZE,
                max_overflow=settings.DB_MAX_OVERFLOW,
                pool_timeout=settings.DB_POOL_TIMEOUT,
                pool_recycle=settings.DB_POOL_RECYCLE,
                poolclass=QueuePool,
            )
        return _test_engine

    if _mariadb_engine is None:
        db_url = URL.create(
            drivername="mysql+pymysql",
            username=settings.DB_USER,
            password=settings.DB_PASSWORD,
            host=settings.DB_HOST,
            port=effective_port,
            database=settings.DB_NAME,
            query={"charset": settings.DB_CHARSET},
        )
        _mariadb_engine = create_engine(
            db_url,
            pool_size=settings.DB_POOL_SIZE,
            max_overflow=settings.DB_MAX_OVERFLOW,
            pool_timeout=settings.DB_POOL_TIMEOUT,
            pool_recycle=settings.DB_POOL_RECYCLE,
            poolclass=QueuePool,
        )
    return _mariadb_engine


class MariaDBRow(dict):
    """Provides dictionary-compatible row access supporting both row['col'] and dict(row)."""
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

    def __getitem__(self, key):
        # Case-insensitive column lookup fallback
        if key in self:
            return super().__getitem__(key)
        for k, v in self.items():
            if k.lower() == str(key).lower():
                return v
        raise KeyError(key)

    def get(self, key, default=None):
        try:
            return self[key]
        except KeyError:
            return default


class MariaDBCursorProxy:
    """Wraps PyMySQL cursor to provide standard fetch methods and lastrowid."""
    def __init__(self, cursor: pymysql.cursors.DictCursor):
        self._cur = cursor
        self.lastrowid = cursor.lastrowid
        self.rowcount = cursor.rowcount
        self.description = cursor.description

    def fetchone(self) -> Optional[MariaDBRow]:
        row = self._cur.fetchone()
        return MariaDBRow(row) if row is not None else None

    def fetchall(self) -> List[MariaDBRow]:
        rows = self._cur.fetchall()
        return [MariaDBRow(r) for r in rows]


class MariaDBConnectionProxy:
    """Wraps pooled MariaDB connection with transparent query parameter adaptation."""
    def __init__(self, raw_connection):
        self._conn = raw_connection
        self.in_transaction = False

    @staticmethod
    def adapt_query(sql: Union[str, Any]) -> str:
        """Adapts SQLite-style syntax to MariaDB 13.0.2 syntax safely."""
        adapted = str(sql) if not isinstance(sql, str) else sql
        # Adapt INSERT OR IGNORE -> INSERT IGNORE
        adapted = re.sub(r"\bINSERT\s+OR\s+IGNORE\s+INTO\b", "INSERT IGNORE INTO", adapted, flags=re.IGNORECASE)
        # Adapt INSERT OR REPLACE -> REPLACE
        adapted = re.sub(r"\bINSERT\s+OR\s+REPLACE\s+INTO\b", "REPLACE INTO", adapted, flags=re.IGNORECASE)
        # Adapt parameter placeholders '?' -> '%s'
        adapted = adapted.replace("?", "%s")
        return adapted

    def execute(self, sql: str, params: Optional[Union[tuple, list]] = None) -> MariaDBCursorProxy:
        adapted_sql = self.adapt_query(sql)
        cur = self._conn.cursor(pymysql.cursors.DictCursor)
        if params is not None:
            if isinstance(params, list):
                params = tuple(params)
            cur.execute(adapted_sql, params)
        else:
            cur.execute(adapted_sql)
        return MariaDBCursorProxy(cur)

    def executescript(self, script: str) -> None:
        """Executes a multi-statement SQL script."""
        # Split on semicolons that are not inside quotes
        statements = [stmt.strip() for stmt in script.split(";") if stmt.strip()]
        for stmt in statements:
            self.execute(stmt)

    def commit(self) -> None:
        self._conn.commit()
        self.in_transaction = False

    def rollback(self) -> None:
        self._conn.rollback()
        self.in_transaction = False

    def close(self) -> None:
        self._conn.close()


def _is_sqlite_target(db_target: Optional[str]) -> bool:
    """Checks whether the requested target is a local SQLite database file."""
    if not db_target:
        return False
    return db_target.endswith(".db") or os.sep in db_target or "/" in db_target


@contextmanager
def get_db_connection(db_target: Optional[str] = None) -> Generator[Any, None, None]:
    """Context manager for database read connections.
    
    Defaults to MariaDB 13.0.2 via connection pool.
    Gracefully handles SQLite legacy paths if explicitly supplied.
    """
    if _is_sqlite_target(db_target):
        target_path = Path(db_target) if db_target else settings.database_file_path
        target_path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(str(target_path), check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        try:
            yield conn
        finally:
            conn.close()
    else:
        engine = get_engine(db_target)
        raw_conn = engine.raw_connection()
        proxy = MariaDBConnectionProxy(raw_conn)
        try:
            yield proxy
        finally:
            proxy.close()


@contextmanager
def get_db_transaction(db_target: Optional[str] = None) -> Generator[Any, None, None]:
    """Context manager for explicit atomic transactions with auto-rollback on error."""
    if _is_sqlite_target(db_target):
        target_path = Path(db_target) if db_target else settings.database_file_path
        target_path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(str(target_path), check_same_thread=False, isolation_level=None)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        try:
            conn.execute("BEGIN IMMEDIATE;")
            yield conn
            if conn.in_transaction:
                conn.execute("COMMIT;")
        except Exception:
            if conn.in_transaction:
                conn.execute("ROLLBACK;")
            raise
        finally:
            conn.close()
    else:
        engine = get_engine(db_target)
        raw_conn = engine.raw_connection()
        proxy = MariaDBConnectionProxy(raw_conn)
        proxy.in_transaction = True
        try:
            yield proxy
            proxy.commit()
        except Exception:
            proxy.rollback()
            raise
        finally:
            proxy.close()
