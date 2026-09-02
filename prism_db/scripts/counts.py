"""Print how many creators and videos are currently saved in the local DB.

Run from the project root: python -m prism_db.scripts.counts

Needs the compose DB up (see ../CLAUDE.md). No YouTube API key required.
"""

import os

import psycopg

from prism_db.retrieve import creator_count, video_count
from prism_db.save import DEFAULT_DSN

dsn = os.environ.get("DATABASE_URL", DEFAULT_DSN)

with psycopg.connect(dsn) as conn:
    print(f"number of creators: {creator_count(conn)}")
    print(f"number of videos:   {video_count(conn)}")
