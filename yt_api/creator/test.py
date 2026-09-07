"""Playground for Creator — build one and inspect what it exposes.

Run from the project root: python -m yt_api.creator.test

The ``Creator(...)`` below hits the real API. ``comment_selector=select(first=10)``
fetches comments for the 10 most recent uploads (~14 quota units).
"""

import io
import os
import sys

from pympler import asizeof
from yt_api.creator.Creator import Creator
from yt_api.creator.components.Uploads.selectors import select


# Titles and comments contain emoji; this console defaults to cp1252.
if isinstance(sys.stdout, io.TextIOWrapper):
    sys.stdout.reconfigure(encoding="utf-8")

API_KEY = os.environ["YOUTUBE_API_KEY"]
HANDLE = "@Agent00"

creator = Creator(
    API_KEY,
    handle=HANDLE,
    num_uploads=10,
    comment_selector=select(first=10),
    comments_per_video=10,
    write_json=False,
)

# What a built Creator exposes.
print("\n=== accessors ===")
print(f"id:           {creator.id}")
print(f"title:        {creator.title}")
print(f"description:  {creator.description[:80]}...")
print(f"created_date: {creator.created_date}")
print(f"subscribers:  {creator.subscriber_count:,}")
print(f"video_titles: {creator.video_titles[:3]}")
print(f"uploads:      {creator.uploads!r}")
#print(f"comments:     {creator.comments}")
print(f"to_dict keys: {list(creator.to_dict())}")

# Size of each individual piece.
print("\n=== piece sizes (bytes) ===")
pieces = {
    "id": creator.id,
    "title": creator.title,
    "description": creator.description,
    "created_date": creator.created_date,
    "subscriber_count": creator.subscriber_count,
    "video_titles": creator.video_titles,
    "channel": creator.channel,
    "uploads": creator.uploads,
    "comments": creator.comments,
}
for name, value in pieces.items():
    print(f"{name + ':':16} {asizeof.asizeof(value)}")

print(f"\nCreator Object size:  {asizeof.asizeof(creator)}")
