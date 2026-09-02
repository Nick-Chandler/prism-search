"""Read simple aggregate counts out of the local Postgres schema (see ``schema.sql``).

Each function takes an open ``psycopg.Connection`` and returns a plain ``int``.
"""

import psycopg


def creator_count(conn: psycopg.Connection) -> int:
    """How many rows are in ``creators``."""
    with conn.cursor() as cur:
        cur.execute("select count(*) from creators")
        row = cur.fetchone()
    return row[0] if row else 0


def video_count(conn: psycopg.Connection) -> int:
    """How many rows are in ``videos``."""
    with conn.cursor() as cur:
        cur.execute("select count(*) from videos")
        row = cur.fetchone()
    return row[0] if row else 0
