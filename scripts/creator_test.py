import os

from yt_api.creator.Creator import Creator

API_KEY = os.environ['YOUTUBE_API_KEY']

creator = Creator(API_KEY, handle="@Agent00")
creator.describe()
