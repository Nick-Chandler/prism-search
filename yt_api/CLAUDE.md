# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with files in `yt_api/`.

## Run commands

Run every module here with `-m` from the project root — not as a bare file path. Each file does an absolute intra-package import (`from yt_api.utils import ...`), which only resolves when the project root is on `sys.path` (e.g. via `-m`, or another script run from the root, like `test.py`):

- `python -m yt_api.videos`
- `python -m yt_api.channels`
- `python -m yt_api.comments`
- `python -m yt_api.video_categories`

`python yt_api/videos.py` (or any of the others, run as a bare path) fails with `ModuleNotFoundError: No module named 'yt_api'`.

## Shared fetcher pattern

`videos.py`, `channels.py`, `comments.py`, and `video_categories.py` each wrap one YouTube Data API v3 `list` endpoint and follow the same shape — mirror this when adding a new resource fetcher (e.g. playlists):

- `PARTS` — tuple of API `part` values requested by default, passed through as the `parts` kwarg
- `_request_<resource>...(client, ..., part_value, api_key, hl)` — "dumb" single HTTP call, no batching/pagination/validation, takes an already-open `httpx.Client`
- `get_<resource>...()` — the public entry point. Owns validation and batching/pagination, prints a one-line result count, and (when `write_json=True`, the default) calls `yt_api/utils.py:write_json()` to dump results to `data/<file>.json`
- The `write_json` import from `utils.py` is aliased to `write_json_file` in every file (`from yt_api.utils import write_json as write_json_file`) — each `get_*` function also has its own `write_json: bool` kwarg, so importing it under the same name would shadow that parameter inside the function body

## Per-file usage

### videos.py

`get_videos(video_ids, api_key, *, parts=PARTS, hl=None, timeout=10.0, write_json=True, auto_batching=False)`

- `MAX_IDS_PER_REQUEST = 50`. `auto_batching=False` (default) raises `ValueError` if you pass more than 50 IDs; `auto_batching=True` splits into chunks of 50 and issues one request per chunk.
- Writes to `data/videos.json`.

### channels.py

`get_channels(api_key, *, channel_ids=None, handles=None, parts=PARTS, hl=None, timeout=10.0, write_json=True, auto_batching=False)`

- `channel_ids` and `handles` are mutually exclusive keyword-only params — pass exactly one (raises `ValueError` otherwise), since channels can be looked up by ID or handle (e.g. `@KevinonYoutube`) but not both.
- `channel_ids` batches the same way as `videos.py` (`MAX_IDS_PER_REQUEST = 50`, `auto_batching`).
- `handles` cannot be batched by the API (`forHandle` accepts one value per request) — looked up one at a time in a loop regardless of `auto_batching`.
- Writes to `data/channels.json`.

### comments.py

Two entry points, both returning **top-level comments only** (`PARTS = ("snippet",)` — no `replies` part, so replies aren't fetched):

- `get_channel_comments(channel_id, api_key, *, num_comments=100, parts=PARTS, hl=None, timeout=10.0, write_json=True)` — uses the `allThreadsRelatedToChannelId` filter, which covers comments on the channel itself plus comments on all of its videos. No video ID needed.
- `get_video_comments(video_id, api_key, *, num_comments=100, parts=PARTS, hl=None, timeout=10.0, write_json=True)` — uses the `videoId` filter for a single video.
- Both page through results via `nextPageToken`, requesting `min(MAX_RESULTS_PER_PAGE, num_comments - len(results))` per page (`MAX_RESULTS_PER_PAGE = 100`, the API's per-page cap), until `num_comments` is reached or the API runs out of pages — e.g. `num_comments=332` makes three 100-comment calls plus one 32-comment call.
- Both write to `data/comment_threads.json` — calling one after the other overwrites the file rather than merging.

### video_categories.py

`get_video_categories(api_key, *, region_code="US", hl="en", parts=PARTS, timeout=10.0, write_json=True)`

- Single request, no ID list/batching/pagination — categories are looked up by region, not by ID.
- Defaults to `region_code="US"`, `hl="en"`.
- Writes to `data/video_categories.json`.

### utils.py

`write_json(data, filename)` — writes `data` as indented JSON (`ensure_ascii=False`, so non-ASCII text like translated titles isn't escaped) to `data/<filename>`, relative to the project root (`Path(__file__).parent.parent`). Shared by all four fetchers above.

## YouTube Data API v3 reference

- Overview / all resources: https://developers.google.com/youtube/v3/docs
- Videos: https://developers.google.com/youtube/v3/docs/videos/list
- Channels: https://developers.google.com/youtube/v3/docs/channels/list
- Video categories: https://developers.google.com/youtube/v3/docs/videoCategories/list
- Comment threads: https://developers.google.com/youtube/v3/docs/commentThreads/list
