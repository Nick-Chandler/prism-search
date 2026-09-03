import csv
import json
import os
import random
from pathlib import Path

from yt_api.fetch.channels import get_channels

CSV_PATH = Path(__file__).parent.parent / "top-youtube-channels.csv"
SAMPLE_SIZE = 50

with open(CSV_PATH, newline="", encoding="utf-8") as f:
    all_ids = [row["Channel ID"] for row in csv.DictReader(f) if row["Channel ID"]]

ids = random.sample(all_ids, SAMPLE_SIZE)

channels = get_channels(os.environ["YOUTUBE_API_KEY"], channel_ids=ids, write_json=False)

total_bytes = len(json.dumps(channels, ensure_ascii=False).encode("utf-8"))
print(f"total JSON size: {total_bytes} bytes ({total_bytes / 1024:.1f} KiB)")
print(f"average per id ({SAMPLE_SIZE}): {total_bytes / SAMPLE_SIZE:.0f} bytes")
