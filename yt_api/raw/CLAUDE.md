# CLAUDE.md

`yt_api/raw/` — one "dumb" function per HTTP call. See `../CLAUDE.md` for the layer map.

## What belongs here

A `_request_*` function does exactly one thing: build the query params, issue one GET with an
**already-open** `httpx.Client`, `raise_for_status()`, and return the parsed `items`. Nothing else.

- **No** batching, pagination, validation, or input normalization — those live in `fetch/`.
- **No** client construction (`fetch/` owns the `with httpx.Client(timeout=...)` block) and **no** `write_json`.
- Takes `part_value` — a single comma-joined string, not the `parts` tuple. `fetch/` does the join.
- Optional params are only added when truthy (`if hl:`, `if page_token:`).
- Endpoint URLs live here as module constants (`ENDPOINT`, plus `PLAYLIST_ITEMS_ENDPOINT` in `channels.py`).

Return shape depends on whether the endpoint paginates:

- Non-paginated: `list[dict[str, object]]` — just `items`.
- Paginated: `tuple[list[dict[str, object]], str | None]` — `(items, next_page_token)`, so `fetch/` can drive the loop.

Every module here has a matching `fetch/` module that imports from it. `video_categories` has no
counterpart here — its single request has no batching/pagination to separate out, so the call stays
inlined in `fetch/video_categories.py`.

## Per-file

### videos.py — `videos.list`

`_request_videos(client, ids, part_value, api_key, hl)` -> `list`

- Sends `id` as a comma-joined string. Enforces no ID-count limit — that is `fetch/videos.py`'s job.

### channels.py — `channels.list` + `playlistItems.list`

`_request_channels_by_id(client, ids, part_value, api_key, hl)` -> `list`

- Comma-joined `id`, same as videos.

`_request_channel_by_handle(client, handle, part_value, api_key, hl)` -> `list`

- Takes **one** handle (`forHandle`). The API doesn't support batching multiple handles in one request, unlike `id` — this signature is singular on purpose.

`_request_playlist_items(client, playlist_id, part_value, api_key, page_token, max_results)` -> `(items, next_page_token)`

- Paginated. Takes **no `hl`** — the endpoint doesn't support it.
- Lives here rather than in a `raw/playlists.py` because it exists to serve `get_uploads`, which is built on top of `get_channels`.

### comments.py — `commentThreads.list`

Two calls that differ only in their filter param:

`_request_comments_by_channel(client, channel_id, part_value, api_key, page_token, max_results, hl, order)` -> `(items, next_page_token)`

- Filter is `allThreadsRelatedToChannelId`. Takes `order`; passes it straight through with no validation (`fetch/channels.py` checks it against `ORDERS`).
- Note: `order=relevance` 400s against this filter — see `../../TODO.md`.

`_request_comments_by_video(client, video_id, part_value, api_key, page_token, max_results, hl, order)` -> `(items, next_page_token)`

- Filter is `videoId`. Takes `order`; passes it straight through with no validation (`fetch/videos.py` checks it against `ORDERS`). Unlike the channel filter, `order=relevance` works here.

## Adding a new one

Copy `videos.py` for a simple `list` endpoint, or the `_request_playlist_items` shape if it
paginates. Keep the parameter order `(client, <filter args>, part_value, api_key[, page_token,
max_results][, hl])`, and add the matching `fetch/` module that imports it.
