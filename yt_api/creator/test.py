"""Playground for Creator — the parameter combinations for building one.

Run from the project root: python -m yt_api.creator.test

Every ``Creator(...)`` below hits the real API. Comment fetching costs one
``commentThreads.list`` unit per selected upload, so these examples keep
``num_uploads`` small and use ``comment_selector`` / ``comments_per_video=0``
to stay cheap (~25 quota units for the whole file).
"""

import io
import os
import sys

from yt_api.creator.Creator import Creator
from yt_api.creator.components.Uploads.selectors import select

# Titles and comments contain emoji; this console defaults to cp1252.
if isinstance(sys.stdout, io.TextIOWrapper):
    sys.stdout.reconfigure(encoding="utf-8")

API_KEY = os.environ["YOUTUBE_API_KEY"]
HANDLE = "@Agent00"


# 1. Minimal — resolve by handle. Pass exactly one of handle / channel_id.
#    comments_per_video=0 skips comment fetching; write_json=False leaves
#    data/creator.json alone.
print("\n=== 1. by handle, metadata + uploads only ===")
creator = Creator(API_KEY, handle=HANDLE, num_uploads=5, comments_per_video=0, write_json=False)
creator.describe()

# 2. Resolve by channel_id instead (reusing the id example 1 resolved).
print("\n=== 2. by channel_id ===")
by_id = Creator(API_KEY, channel_id=creator.id, num_uploads=5, comments_per_video=0, write_json=False)
print(by_id)

# 3. comment_selector picks WHICH uploads get comments; comments_per_video caps
#    how many per video. select(...) builds the selector from selectors.py's
#    primitives — no lambda/partial. select(first=2) -> the 2 most recent uploads.
print("\n=== 3. comments for the first 2 uploads, 5 each ===")
few = Creator(
    API_KEY,
    handle=HANDLE,
    num_uploads=10,
    comment_selector=select(first=2),
    comments_per_video=5,
    write_json=False,
)
for video_id, threads in few.comments.items():
    print(f"  {video_id}: {len(threads)} comments")

# 4. select steps compose in order: first_n -> every_nth -> sample. It also
#    takes sample_k / seed.
print("\n=== 4. composed selector: select(first=6, every=2) ===")
composed = Creator(
    API_KEY,
    handle=HANDLE,
    num_uploads=10,
    comment_selector=select(first=6, every=2),
    comments_per_video=3,
    write_json=False,
)
print(f"  fetched comments for: {list(composed.comments)}")

# 5. write_json=True (the default) dumps to data/creator.json; timeout is the
#    per-request cap in seconds.
print("\n=== 5. write to data/creator.json ===")
Creator(API_KEY, handle=HANDLE, num_uploads=3, comments_per_video=0, timeout=15.0)

# What a built Creator exposes.
print("\n=== accessors (from example 1) ===")
print(f"id:           {creator.id}")
print(f"title:        {creator.title}")
print(f"description:  {creator.description[:80]}...")
print(f"created_date: {creator.created_date}")
print(f"subscribers:  {creator.subscriber_count:,}")
print(f"video_titles: {creator.video_titles[:3]}")
print(f"uploads:      {creator.uploads!r}")
print(f"comments:     {creator.comments}")
print(f"to_dict keys: {list(creator.to_dict())}")
