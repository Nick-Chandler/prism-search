import os
import time

from get_channels import get_channels
from get_comments import get_comment_threads
from get_videos import get_videos

video_ids = ["p_9cWFJlcZw","kMEglQEiR5A","pVzaHgW0z-k"]
channel_handles = ["@Agent00","@Sayakas_Digital_Attic"]
channel_id = "UCh2aTKSbIyxpnOsbHsmV-ig"
API_KEY = os.environ['YOUTUBE_API_KEY']

start = time.perf_counter()

get_videos(video_ids, API_KEY)
get_channels(API_KEY, handles=channel_handles)
get_comment_threads(channel_id, API_KEY)

elapsed = time.perf_counter() - start
print(f"Test.py took {elapsed:.2f} seconds to complete")
