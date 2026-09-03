"""Populate the ``channel_raw`` table from ``top-youtube-channels.csv``.

Reads channel IDs from the CSV in batches of 50, fetches each batch with a
single ``get_channels`` call (``auto_batching`` off), and upserts the id plus
the full ``channels.list`` JSON resource into ``channel_raw`` before moving on
to the next batch — so rows land 50 at a time, not all at the end.

Run ``python -m prism_db.tasks.populate_channel_raw`` from the project root
(needs ``PRISM_DB_URL`` and ``YOUTUBE_API_KEY`` in the environment).
"""

import csv
import os
from pathlib import Path

from sqlalchemy import MetaData, Table, create_engine
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.engine import Engine

from yt_api.fetch.channels import MAX_IDS_PER_REQUEST, get_channels

CSV_PATH = Path(__file__).parent.parent.parent / "top-youtube-channels.csv"


def populate_channel_raw(engine: Engine, api_key: str) -> None:
    """Fetch every channel in the CSV in batches of MAX_IDS_PER_REQUEST and
    upsert each batch into ``channel_raw`` as its own transaction."""
    channel_raw = Table("channel_raw", MetaData(), autoload_with=engine)

    with open(CSV_PATH, newline="", encoding="utf-8") as f:
        ids = [row["Channel ID"] for row in csv.DictReader(f) if row["Channel ID"]]

    for start in range(0, len(ids), MAX_IDS_PER_REQUEST):
        batch = ids[start : start + MAX_IDS_PER_REQUEST]
        channels = get_channels(api_key, channel_ids=batch, write_json=False)

        # API silently drops IDs that don't resolve, so key off the response.
        rows = [{"channel_id": channel["id"], "metadata": channel} for channel in channels]
        stmt = insert(channel_raw)
        stmt = stmt.on_conflict_do_update(
            index_elements=["channel_id"],
            set_={"metadata": stmt.excluded.metadata},
        )
        with engine.begin() as conn:
            conn.execute(stmt, rows)

        print(f"batch {start // MAX_IDS_PER_REQUEST + 1}: saved {len(rows)} channel_raw rows")


if __name__ == "__main__":
    url = os.environ["PRISM_DB_URL"]
    populate_channel_raw(create_engine(url), os.environ["YOUTUBE_API_KEY"])
