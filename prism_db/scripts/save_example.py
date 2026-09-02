"""Build the example Creator and write it to the local Postgres DB.

Run from the project root: python -m prism_db.scripts.save_example

Needs YOUTUBE_API_KEY set and the compose DB up (see ../CLAUDE.md). Uses a small
num_uploads + comment_selector so it doesn't spend ~54 YouTube quota units.
"""

import os

import psycopg

from prism_db.save import DEFAULT_DSN, save_creator
from prism_db.scripts._example import HANDLE
from yt_api.creator.Creator import Creator
from yt_api.creator.components.Uploads.selectors import select

dsn = os.environ.get("DATABASE_URL", DEFAULT_DSN)

creator = Creator(
    os.environ["YOUTUBE_API_KEY"],
    handle=HANDLE,
    num_uploads=10,
    comment_selector=select(first=5),
    comments_per_video=10,
    write_json=False,
)

with psycopg.connect(dsn) as conn:
    save_creator(conn, creator)

print(f"saved {HANDLE} -> {creator.id}")
