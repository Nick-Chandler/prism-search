"""Write a Creator's data into the local Postgres schema (see ``schema.sql``).

One entry point, ``save_creator(conn, creator)``: upserts the channel row and one
row per upload in a single transaction. Comments are flattened to their text
bodies for the ``videos.comments`` array — no other comment metadata is kept.

Run ``python -m prism_db.save`` from the project root for a live end-to-end smoke
test (fetches ``@Agent00`` and writes to ``DATABASE_URL``, or the local compose
DB if that's unset).
"""

import os

import psycopg

from yt_api.creator.Creator import Creator

DEFAULT_DSN = "postgresql://prism:prism@localhost:5432/prism"

_UPSERT_CREATOR = """
    insert into creators (
        channel_id, title, description, published_at, thumbnail_url,
        subscriber_count, view_count, video_count
    )
    values (%s, %s, %s, %s, %s, %s, %s, %s)
    on conflict (channel_id) do update set
        title            = excluded.title,
        description      = excluded.description,
        published_at     = excluded.published_at,
        thumbnail_url    = excluded.thumbnail_url,
        subscriber_count = excluded.subscriber_count,
        view_count       = excluded.view_count,
        video_count      = excluded.video_count,
        fetched_at       = now()
"""

_UPSERT_VIDEO = """
    insert into videos (
        video_id, channel_id, title, description, published_at,
        view_count, like_count, duration, comments
    )
    values (%s, %s, %s, %s, %s, %s, %s, %s, %s)
    on conflict (video_id) do update set
        channel_id   = excluded.channel_id,
        title        = excluded.title,
        description  = excluded.description,
        published_at = excluded.published_at,
        view_count   = excluded.view_count,
        like_count   = excluded.like_count,
        duration     = excluded.duration,
        comments     = excluded.comments,
        fetched_at   = now()
"""


def _comment_bodies(threads: list[dict[str, object]]) -> list[str]:
    """The ``textOriginal`` of each top-level comment thread, skipping any without one."""
    bodies: list[str] = []
    for thread in threads:
        node: object = thread
        for key in ("snippet", "topLevelComment", "snippet", "textOriginal"):
            node = node.get(key) if isinstance(node, dict) else None
        if isinstance(node, str) and node:
            bodies.append(node)
    return bodies


def save_creator(conn: psycopg.Connection, creator: Creator) -> None:
    """Upsert ``creator`` and its uploads into ``creators`` / ``videos``.

    Keyed on ``channel_id`` / ``video_id`` — re-saving the same creator updates
    the rows in place and bumps ``fetched_at``. Runs as one transaction, so a
    failure part-way leaves the DB untouched.
    """
    channel_row = (
        creator.id,
        creator.title,
        creator.description,
        creator.created_date or None,  # "" -> NULL (the column is timestamptz)
        creator.thumbnail_url,
        creator.subscriber_count,
        creator.view_count,
        creator.video_count,
    )

    video_rows = [
        (
            video.video_id,
            creator.id,
            video.title,
            video.description,
            video.published_at or None,
            video.view_count,
            video.like_count,
            video.duration,
            _comment_bodies(video.comments),
        )
        for video in creator.uploads
    ]

    with conn.transaction(), conn.cursor() as cur:
        cur.execute(_UPSERT_CREATOR, channel_row)
        if video_rows:
            cur.executemany(_UPSERT_VIDEO, video_rows)

    print(f"saved creator {creator.id}: 1 channel row, {len(video_rows)} video rows")


if __name__ == "__main__":
    dsn = os.environ.get("DATABASE_URL", DEFAULT_DSN)
    creator = Creator(os.environ["YOUTUBE_API_KEY"], handle="@Agent00", write_json=False)
    with psycopg.connect(dsn) as conn:
        save_creator(conn, creator)
