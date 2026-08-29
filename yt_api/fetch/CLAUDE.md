# CLAUDE.md

`yt_api/fetch/` — the public entry points. See `../CLAUDE.md` for the layer map.

## What belongs here

Everything "smart" about a request sits in a `get_*` function:

- **Validation** — mutually exclusive kwargs, batch-size limits, allowed enum values. Raise `ValueError` with a plain message.
- **Input normalization** — channel ID vs. handle, `parts` tuple to comma-joined `part_value`.
- **Batching / pagination** — the loops over `_request_*` calls from the matching `raw/` module.
- **Client lifetime** — open one `with httpx.Client(timeout=timeout) as client:` and reuse it for every request in the call.
- **Output** — print a one-line result count, then `write_json_file(results, "<name>.json")` when `write_json=True` (the default).

Each module also has an `if __name__ == "__main__":` block with a small hard-coded example, run via
`python -m yt_api.fetch.<module>` from the project root.

All entry points return `list[dict[str, object]]` (raw API resources, unmodified). Non-2xx responses
propagate as `httpx.HTTPStatusError`. IDs that don't resolve are silently omitted by the API —
compare returned `id` values against your input to detect misses.

Common kwargs across every `get_*`: `parts=PARTS`, `hl=None`, `timeout=10.0`, `write_json=True`.

## Per-file

### videos.py (`raw/videos.py`)

`get_videos(video_ids, api_key, *, parts=PARTS, hl=None, timeout=10.0, write_json=True, auto_batching=False)`

- `MAX_IDS_PER_REQUEST = 50`. `auto_batching=False` (default) raises `ValueError` if you pass more than 50 IDs; `auto_batching=True` splits into chunks of 50 and issues one request per chunk.
- Writes to `data/videos.json`.

`get_video_comments(video_id, api_key, *, num_comments=100, parts=COMMENT_PARTS, order="relevance", hl=None, timeout=10.0, write_json=True)`

- Wraps `commentThreads.list` (`raw/comments.py`) rather than `videos.list` — it lives here because it's keyed on a video ID. Uses the `videoId` filter for a single video.
- `order` is the API's sort order, one of `ORDERS = ("relevance", "time")` (raises `ValueError` otherwise); defaults to `"relevance"`. Unlike the channel-wide filter, `videoId` accepts `order=relevance` fine — it's the API's own default here.
- Returns **top-level comments only** (`COMMENT_PARTS = ("snippet",)` — no `replies` part).
- Pages as described under "Comment pagination" below. Writes to `data/comment_threads.json`.

### channels.py (`raw/channels.py`)

Three entry points. `channels.py` is a deliberate exception to "one module per resource" — its
`get_uploads` also wraps `playlistItems.list`, because it's built on top of `get_channels` rather
than being a standalone resource, and `get_channel_comments` wraps `commentThreads.list` because
it's keyed on a channel ID.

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
- Pages `playlistItems.list` via `nextPageToken` with the same accumulation loop as the comment fetchers (`MAX_RESULTS_PER_PAGE = 50`, the API's per-page cap for this endpoint). `playlistItems.list` takes no `hl`.
- Output is a flat list of playlist items, written to `data/uploads.json`.
- `UPLOADS_PARTS = ("snippet", "contentDetails")`; entries for deleted/private videos are left in.

`get_channel_comments(channel_id, api_key, *, num_comments=100, parts=COMMENT_PARTS, order="relevance", hl=None, timeout=10.0, write_json=True)`

- Wraps `commentThreads.list` (`raw/comments.py`), using the `allThreadsRelatedToChannelId` filter — covers comments on the channel itself plus comments on all of its videos. No video ID needed.
- `order` is the API's sort order, one of `ORDERS = ("relevance", "time")` (raises `ValueError` otherwise); defaults to `"relevance"` (the API's own default is `"time"`).
- Careful: that default currently 400s — the channel-wide filter rejects `order=relevance`. See `../../TODO.md`; `scripts/test.py` is broken as it stands.
- Pages as described under "Comment pagination" below. Writes to `data/comment_threads.json`.

### Comment pagination (`raw/comments.py`)

There is no `comments.py` here — `commentThreads.list` has two filters, and each entry point lives
with the resource its ID belongs to: `get_channel_comments` in `channels.py`, `get_video_comments`
in `videos.py`. Both modules define their own `COMMENT_PARTS = ("snippet",)` and
`COMMENTS_MAX_RESULTS_PER_PAGE = 100` (named apart from the modules' own `PARTS` /
`MAX_RESULTS_PER_PAGE`).

Both entry points:

- Return **top-level comments only** — no `replies` part, so replies aren't fetched.
- Page through results via `nextPageToken`, requesting `min(COMMENTS_MAX_RESULTS_PER_PAGE, num_comments - len(results))` per page (100 is the API's per-page cap), until `num_comments` is reached or the API runs out of pages — e.g. `num_comments=332` makes three 100-comment calls plus one 32-comment call.
- Write to `data/comment_threads.json` — calling one after the other overwrites the file rather than merging.

### video_categories.py (no `raw/` counterpart)

`get_video_categories(api_key, *, region_code="US", hl="en", parts=PARTS, timeout=10.0, write_json=True)`

- Single request, no ID list/batching/pagination — categories are looked up by region, not by ID. The `ENDPOINT` constant and the `client.get` call are inlined here rather than split into `raw/`.
- Defaults to `region_code="US"`, `hl="en"`.
- Writes to `data/video_categories.json`.

## Adding a new resource fetcher

`videos.py`, `channels.py`, and `video_categories.py` each wrap a YouTube Data API v3 `list`
endpoint and follow the same shape — mirror it (e.g. for playlists): a `PARTS` tuple, a
`get_*` entry point here, a `_request_*` helper in `raw/`, and a `tests/test_<resource>.py` that
patches the helper.
