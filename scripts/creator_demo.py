"""Build a Creator against the real API and print what it collected.

Run from the project root: python -m scripts.creator_demo
"""

import os
import sys
import time

from yt_api.creator.Creator_obj import Creator, _str_field

# Channel titles and comments contain emoji; this console defaults to cp1252.
sys.stdout.reconfigure(encoding="utf-8")

API_KEY = os.environ["YOUTUBE_API_KEY"]
handle = "@Agent00"

start = time.perf_counter()
creator = Creator(API_KEY, handle=handle)
elapsed = time.perf_counter() - start

print(f"\n{creator!r}")

print(f"\nid:          {creator.id}")
print(f"title:       {creator.title}")
print(f"description: {creator.description[:200]}")

print(f"\nvideo titles ({len(creator.video_titles)}):")
for title in creator.video_titles[:10]:
    print(f"  - {title}")

for order, threads in creator.comments.items():
    print(f"\n{order} comments ({len(threads)}):")
    for thread in threads[:10]:
        text = _str_field(thread, "snippet", "topLevelComment", "snippet", "textOriginal")
        print(f"  - {text[:100]}")

print(f"\ncreator_demo.py took {elapsed:.2f} seconds to fetch")
