"""Playground for Uploads against the real API.

Run from the project root: python -m yt_api.creator.components.Uploads.test
"""

import io
import os
import sys

from yt_api.creator.components.Uploads.Uploads import Uploads
from yt_api.creator.components.Uploads.selectors import first_n
from yt_api.fetch.channels import get_uploads

# Titles and comments contain emoji; this console defaults to cp1252.
if isinstance(sys.stdout, io.TextIOWrapper):
    sys.stdout.reconfigure(encoding="utf-8")

API_KEY = os.environ["YOUTUBE_API_KEY"]
HANDLE = "@Agent00"

items = get_uploads(API_KEY, handle=HANDLE, num_videos=10, write_json=False)
uploads = Uploads(items, API_KEY)
print(uploads)

# Indexing and iteration yield a Video per upload.
print(f"\nuploads[0]: {uploads[0]}")

print("\nall uploads:")
for video in uploads:
    print(f"  {video}")

# Fetch comments for the first 3, then re-check those views.
uploads.add_comments(first_n(uploads.video_ids, 3))
print("\nafter add_comments on first 3:")
for video in uploads:
    print(f"  {video.video_id}: {len(video.comments)} comments")
