# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with files in `yt_api/`.

## Run commands

Run every module here with `-m` from the project root — not as a bare file path. Each file does an absolute intra-package import (`from yt_api.utils import ...`), which only resolves when the project root is on `sys.path` (e.g. via `-m`, or another script run from the root, like `python -m scripts.test`):

- `python -m yt_api.fetch.videos`
- `python -m yt_api.fetch.channels`
- `python -m yt_api.fetch.comments`
- `python -m yt_api.fetch.video_categories`
- `python -m yt_api.creator.creator`
- `python -m yt_api.creator.Creator_obj`

`python yt_api/fetch/videos.py` (or any of the others, run as a bare path) fails with `ModuleNotFoundError: No module named 'yt_api'`.

## Two-layer structure

- `yt_api/raw/` — one "dumb" function per HTTP call: no batching, pagination, or validation, just params in and parsed JSON out. Takes an already-open `httpx.Client`.
- `yt_api/fetch/` — the public entry points. Own validation, batching/pagination, input normalization (e.g. channel ID vs. handle), print a one-line result count, and (when `write_json=True`, the default) call `yt_api/utils.py:write_json()` to dump results to `data/<file>.json`.
- `yt_api/creator/` — a composition layer *above* `fetch/`. Wraps no endpoint of its own; it calls existing `get_*` entry points and combines their output into one file. Two parallel implementations of the same collection: `creator.py` (a function returning a dict) and `Creator_obj.py` (an object). See "Per-file usage" below.

`fetch/` modules import their `_request_*` helpers from the matching `raw/` module. `raw/videos.py` ↔ `fetch/videos.py`, `raw/channels.py` ↔ `fetch/channels.py`, `raw/comments.py` ↔ `fetch/comments.py`. `video_categories.py` has no `raw/` counterpart — its single request has no batching/pagination logic to separate out, so it lives entirely in `fetch/video_categories.py` (call still inlined, as before).

`videos.py`, `channels.py`, `comments.py`, and `video_categories.py` each wrap one YouTube Data API v3 `list` endpoint and follow the same shape — mirror this when adding a new resource fetcher (e.g. playlists). (`channels.py` is a deliberate exception: its `get_uploads` also wraps `playlistItems.list`, because it's built on top of `get_channels` rather than being a standalone resource — both the `_request_playlist_items` helper and the endpoint constant live in `raw/channels.py` alongside the channel-lookup helpers.)

- `PARTS` — tuple of API `part` values requested by default, passed through as the `parts` kwarg. Lives in `fetch/`.
- `_request_<resource>...(client, ..., part_value, api_key[, hl])` — "dumb" single HTTP call, no batching/pagination/validation, takes an already-open `httpx.Client` (`hl` is omitted where the endpoint doesn't support it, e.g. `_request_playlist_items`). Lives in `raw/`.
- `get_<resource>...()` — the public entry point. Owns validation and batching/pagination, prints a one-line result count, and (when `write_json=True`, the default) calls `yt_api/utils.py:write_json()` to dump results to `data/<file>.json`. Lives in `fetch/`.
- The `write_json` import from `utils.py` is aliased to `write_json_file` in every `fetch/` file (`from yt_api.utils import write_json as write_json_file`) — each `get_*` function also has its own `write_json: bool` kwarg, so importing it under the same name would shadow that parameter inside the function body

## Per-file usage

### fetch/videos.py (raw/videos.py)

`get_videos(video_ids, api_key, *, parts=PARTS, hl=None, timeout=10.0, write_json=True, auto_batching=False)`

- `MAX_IDS_PER_REQUEST = 50`. `auto_batching=False` (default) raises `ValueError` if you pass more than 50 IDs; `auto_batching=True` splits into chunks of 50 and issues one request per chunk.
- Writes to `data/videos.json`.

### fetch/channels.py (raw/channels.py)

`get_channels(api_key, *, channel_ids=None, handles=None, parts=PARTS, hl=None, timeout=10.0, write_json=True, auto_batching=False)`

- `channel_ids` and `handles` are mutually exclusive keyword-only params — pass exactly one (raises `ValueError` otherwise), since channels can be looked up by ID or handle (e.g. `@KevinonYoutube`) but not both.
- `channel_ids` batches the same way as `videos.py` (`MAX_IDS_PER_REQUEST = 50`, `auto_batching`).
- `handles` cannot be batched by the API (`forHandle` accepts one value per request) — looked up one at a time in a loop regardless of `auto_batching`.
- Writes to `data/channels.json`.

`get_uploads(api_key, *, channel_id=None, handle=None, num_videos=100, parts=UPLOADS_PARTS, hl=None, timeout=10.0, write_json=True)`

- One channel per call — pass exactly one of `channel_id` / `handle` (raises `ValueError` otherwise).
- Returns up to `num_videos` upload entries from that channel's auto-generated "uploads" playlist (`contentDetails.relatedPlaylists.uploads`).
- Calls `get_channels(..., write_json=False)` internally to resolve the channel, so it does **not** rewrite `data/channels.json`.
- Raises `ValueError` if the channel doesn't resolve or has no uploads playlist.
- Pages `playlistItems.list` via `nextPageToken` with the same accumulation loop as `comments.py` (`MAX_RESULTS_PER_PAGE = 50`, the API's per-page cap for this endpoint). `playlistItems.list` takes no `hl`.
- Output is a flat list of playlist items, written to `data/uploads.json`.
- `UPLOADS_PARTS = ("snippet", "contentDetails")`; entries for deleted/private videos are left in.

### fetch/comments.py (raw/comments.py)

Two entry points, both returning **top-level comments only** (`PARTS = ("snippet",)` — no `replies` part, so replies aren't fetched):

- `get_channel_comments(channel_id, api_key, *, num_comments=100, parts=PARTS, order="relevance", hl=None, timeout=10.0, write_json=True)` — uses the `allThreadsRelatedToChannelId` filter, which covers comments on the channel itself plus comments on all of its videos. No video ID needed. `order` is the API's sort order, one of `ORDERS = ("relevance", "time")` (raises `ValueError` otherwise); defaults to `"relevance"` (the API's own default is `"time"`). `get_video_comments` has no `order` param — it always gets the API default.
- `get_video_comments(video_id, api_key, *, num_comments=100, parts=PARTS, hl=None, timeout=10.0, write_json=True)` — uses the `videoId` filter for a single video.
- Both page through results via `nextPageToken`, requesting `min(MAX_RESULTS_PER_PAGE, num_comments - len(results))` per page (`MAX_RESULTS_PER_PAGE = 100`, the API's per-page cap), until `num_comments` is reached or the API runs out of pages — e.g. `num_comments=332` makes three 100-comment calls plus one 32-comment call.
- Both write to `data/comment_threads.json` — calling one after the other overwrites the file rather than merging.

### fetch/video_categories.py (no raw/ counterpart)

`get_video_categories(api_key, *, region_code="US", hl="en", parts=PARTS, timeout=10.0, write_json=True)`

- Single request, no ID list/batching/pagination — categories are looked up by region, not by ID.
- Defaults to `region_code="US"`, `hl="en"`.
- Writes to `data/video_categories.json`.

### creator/creator.py (no raw/ counterpart — composes fetch/)

`get_creator(api_key, *, channel_id=None, handle=None, num_uploads=50, comments_rel=0, comments_rec=100, timeout=10.0, write_json=True)`

- The only module outside `fetch/` that's a public entry point. Makes no HTTP calls itself — it calls `get_channels`, `get_uploads`, and `get_channel_comments`, each with `write_json=False`, so a run touches **only** `data/creator.json` and leaves `channels.json` / `uploads.json` / `comment_threads.json` alone.
- One channel per call — pass exactly one of `channel_id` / `handle` (raises `ValueError` otherwise). A handle is resolved to its channel ID first, since `get_channel_comments` accepts IDs only.
- Returns a **dict**, not a list — the one fetcher that does:
  ```
  {"channel": {...}, "uploads": [...], "comments": {"relevance": [...], "time": [...]}}
  ```
- `comments_rel` / `comments_rec` are the comment counts for relevance and time (recency) ordering. A count of `0` **skips that request entirely**; the key stays present holding `[]`, so the output shape is constant. Defaults pull 100 recency comments and no relevance ones.
- **`comments_rel` must be 0 for now** — a non-zero value raises `ValueError` before any request goes out. The API rejects `order=relevance` on the channel-wide filter with a 400; see `TODO.md` for the details and the workaround.
- Raises `ValueError` if the channel doesn't resolve or has no `id`.
- Quota cost at defaults is **4 units**: 2 × `channels.list` (see `TODO.md` — one is a redundant re-resolve inside `get_uploads`), 1 × `playlistItems.list`, 1 × `commentThreads.list`. Each 100 extra comments or 50 extra uploads adds a unit.

### creator/Creator_obj.py

`Creator(api_key, *, channel_id=None, handle=None, num_uploads=50, comments_rel=0, comments_rec=100, timeout=10.0, write_json=True)`

- Same data as `get_creator`, wrapped in an object. **`__init__` does the fetching** — constructing a `Creator` makes the API calls and returns a populated instance.
- A **deliberate duplicate** of `get_creator`'s logic, not a wrapper around it — the two are parallel implementations and neither imports the other. Guards and defaults (notably the `comments_rel` restriction) have to be changed in both; see `TODO.md`.
- Attributes: `id` (resolved channel ID), `channel`, `uploads`, `comments` (the `{"relevance": [...], "time": [...]}` dict) — same shape as the `get_creator` dict.
- Accessors for the fields the LLM step will want: `title`, `description`, `video_titles`. All built on the module-level `_str_field(source, *path)` helper, which walks nested dicts and returns `""` if any step is missing, so raw-API gaps degrade instead of raising. `video_titles` drops empty titles, which is how `playlistItems` placeholders for deleted/private videos show up.
- `to_dict()` returns the same shape `get_creator` does, and is what gets written to `data/creator.json`. `__repr__` gives `Creator(id=..., title=..., uploads=N, comments=N)`.
- Both this and `creator.py` write `data/creator.json` — they're alternate paths to the same data, so whichever ran last wins.

### utils.py

`write_json(data, filename)` — writes `data` (any JSON-serializable value: a list of resource dicts from `fetch/`, a single dict from `creator/`) as indented JSON (`ensure_ascii=False`, so non-ASCII text like translated titles isn't escaped) to `data/<filename>`, relative to the project root (`Path(__file__).parent.parent`). Shared by every `get_*` fetcher above.

## Tests

`../tests/` (one file per module: `test_videos.py`, `test_channels.py`, `test_comments.py`, `test_video_categories.py`, `test_creator.py`, `test_creator_obj.py`, `test_utils.py`) covers the "smart" logic in each `get_*` function — validation, batching, and pagination — by monkeypatching the `_request_<resource>...` functions (imported into the `fetch/` module, so tests patch e.g. `yt_api.fetch.channels._request_channels_by_id`, not the `raw/` module) to return canned data instead of hitting the network. Since `video_categories.py` has no `_request_*` helper (the call is inlined), its tests monkeypatch `httpx.Client.get` directly instead.

`test_channels.py` also monkeypatches `get_channels` itself for the `get_uploads` tests, since `get_uploads` is layered on top of `get_channels` rather than calling a `_request_*` helper directly. `test_creator.py` and `test_creator_obj.py` follow that same approach for their whole module — they patch all three composed `get_*` functions (as imported into `yt_api.creator.creator` / `yt_api.creator.Creator_obj`), since neither has `_request_*` helpers of its own.

This intentionally does not verify YouTube's actual response shape or field names — that's what running `scripts/test.py` against the real API is for. When adding a new resource fetcher, mirror this split: mock the `_request_*` function (or `httpx.Client.get` if there isn't one) to test the logic you wrote, not the API itself.

Run with `pytest` (or `python -m pytest`) from the project root — `pyproject.toml` sets `pythonpath = ["."]` so `yt_api` resolves either way.

## API quota limits

Current quotas for our Google Cloud project (default tier, all adjustable via console):

| Limit | Per day | Per minute |
| --- | --- | --- |
| Queries | 10,000 | 1,800,000 |
| Search queries | 100 | 100 |
| Video batch get stats queries | 10,000 | 600 |
| Video uploads | 100 | 100 |
| Queries per minute per user | — | 180,000 |

Keep these in mind when adding fetchers or writing scripts — the 10,000 queries/day cap is the one that bites, and `search.list` is separately capped at 100/day, so avoid it where a cheaper endpoint (e.g. resolving a channel by handle) will do.

## YouTube Data API v3 reference

- Overview / all resources: https://developers.google.com/youtube/v3/docs
- Videos: https://developers.google.com/youtube/v3/docs/videos/list
- Channels: https://developers.google.com/youtube/v3/docs/channels/list
- Playlist items: https://developers.google.com/youtube/v3/docs/playlistItems/list
- Video categories: https://developers.google.com/youtube/v3/docs/videoCategories/list
- Comment threads: https://developers.google.com/youtube/v3/docs/commentThreads/list
