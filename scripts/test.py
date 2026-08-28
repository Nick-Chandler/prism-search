import os
import time

from yt_api.fetch.channels import get_channels, get_uploads
from yt_api.fetch.comments import get_channel_comments
from yt_api.fetch.videos import get_videos

API_KEY = os.environ['YOUTUBE_API_KEY']
video_ids = ["p_9cWFJlcZw","kMEglQEiR5A","pVzaHgW0z-k"]
channel_handles = ["@Agent00","@Sayakas_Digital_Attic"]
channel_id = "UCh2aTKSbIyxpnOsbHsmV-ig"

start = time.perf_counter()

get_videos(video_ids, API_KEY)
get_channels(API_KEY, handles=channel_handles)
get_uploads(API_KEY, handle="@Agent00", num_videos=50)
get_channel_comments(channel_id, API_KEY)

elapsed = time.perf_counter() - start
print(f"Test.py took {elapsed:.2f} seconds to complete")
