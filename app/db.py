"""
Database connection management.

Connection settings are read from environment variables so that no
credentials are ever committed to the repository. Copy .env.example to
.env and fill in your own values, or export the variables directly.
"""

import os
import sys
from contextlib import contextmanager

import psycopg2
from psycopg2.extras import RealDictCursor

DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": os.getenv("DB_PORT", "5432"),
    "dbname": os.getenv("DB_NAME", "ecommerce"),
    "user": os.getenv("DB_USER", "postgres"),
    "password": os.getenv("DB_PASSWORD", ""),
}

_connection = None


def get_connection():
    """Return the shared connection, opening it on first use."""
    global _connection
    if _connection is None or _connection.closed:
        try:
            _connection = psycopg2.connect(**DB_CONFIG)
        except psycopg2.OperationalError as exc:
            print("\nCould not connect to the database.")
            print(f"  host={DB_CONFIG['host']} port={DB_CONFIG['port']} "
                  f"dbname={DB_CONFIG['dbname']} user={DB_CONFIG['user']}")
            print(f"  {exc}")
            print("Check that PostgreSQL is running and that your "
                  "environment variables are set.\n")
            sys.exit(1)
    return _connection


@contextmanager
def cursor(commit=False):
    """
    Yield a dictionary cursor.

    When commit=True the surrounding block is treated as a single
    transaction: it commits on success and rolls back on any exception,
    so a partially applied write can never be left behind.
    """
    conn = get_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    try:
        yield cur
        if commit:
            conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()


def close_connection():
    """Close the shared connection on shutdown."""
    global _connection
    if _connection is not None and not _connection.closed:
        _connection.close()
        _connection = None
