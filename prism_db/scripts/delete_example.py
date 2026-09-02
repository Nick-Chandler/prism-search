"""Delete the example Creator from the local Postgres DB.

Run from the project root: python -m prism_db.scripts.delete_example

Its ``videos`` rows go too, via the ``on delete cascade`` FK. Needs
YOUTUBE_API_KEY set (to resolve the handle to its channel_id) and the compose
DB up.
"""

import os

import psycopg

from prism_db.save import DEFAULT_DSN
from prism_db.scripts._example import HANDLE, resolve_channel_id

dsn = os.environ.get("DATABASE_URL", DEFAULT_DSN)
channel_id = resolve_channel_id(os.environ["YOUTUBE_API_KEY"])

with psycopg.connect(dsn) as conn:
    videos = conn.execute(
        "select count(*) from videos where channel_id = %s", (channel_id,)
    ).fetchone()[0]
    deleted = conn.execute(
        "delete from creators where channel_id = %s", (channel_id,)
    ).rowcount

print(f"{HANDLE} ({channel_id}): deleted {deleted} creator row, {videos} videos cascaded")
