# CLAUDE.md

`yt_api/creator/` — the composition layer above `fetch/`. See `../CLAUDE.md` for the layer map.

## What belongs here

Nothing in this folder makes an HTTP call or touches `raw/`. Each module calls existing `fetch/`
entry points with `write_json=False` and combines their output into one shape — so a run touches
**only** `data/creator.json` and leaves `channels.json` / `uploads.json` / `comment_threads.json`
alone. `Creator.py` uses `get_channels` plus `get_uploads` / `get_videos` / `get_video_comments`
(the last three via the `components/Uploads` object); `deprecated/creator.py` uses `get_channels`,
`get_uploads`, and `get_channel_comments` — see "Two parallel implementations" for why they differ.

This is the layer the LLM "distillation" step will read from, so it's where accessors for
channel-level text (title, description, video titles) belong.

Still shared by both modules:

- One channel per call — pass exactly one of `channel_id` / `handle` (raises `ValueError` otherwise). A handle is resolved to its channel ID first (the downstream fetchers take IDs only).
- Raises `ValueError` if the channel doesn't resolve or has no `id`.
- Both return a **dict** (unlike every `fetch/` entry point, which returns a list) and both write `data/creator.json`.

Everything about **comments and output shape has diverged** — see "Two parallel implementations".

Quota cost:

- `get_creator` (deprecated) at defaults: **4 units** — 2 x `channels.list` (see `../../TODO.md` — one is a redundant re-resolve inside `get_uploads`), 1 x `playlistItems.list`, 1 x `commentThreads.list`.
- `Creator` at defaults: **~4 + N units**, N = number of uploads comments are fetched for (all of them unless `comment_selector` narrows it) — 2 x `channels.list`, 1 x `playlistItems.list`, 1 x `videos.list` (batched resource fetch in `Uploads`), then 1 x `commentThreads.list` **per selected upload** (`commentThreads.list` can't be batched). So the default `num_uploads=50` with no selector is ~54 units; pass a `comment_selector` (or `comments_per_video=0`) to cut that. Passing `channel_metadata` drops one `channels.list` (the re-resolve inside `get_uploads` stays).

## Two parallel implementations

`deprecated/creator.py` and `Creator.py` are the **same collection written twice** — a function returning a
dict, and an object. Neither imports the other; they are deliberate duplicates, not wrapper and
wrappee. Guards, defaults, and the fetch sequence have to be changed in **both**, and both have
their own test file. `../../TODO.md` tracks retiring one (most likely `deprecated/creator.py`, with
`get_creator` becoming `Creator(...).to_dict()`).

They have since **diverged** — keep the channel-resolution guards in sync, but not the rest:

| | `deprecated/creator.py` (`get_creator`) | `Creator.py` (`Creator`) |
| --- | --- | --- |
| uploads | raw `playlistItems` list from `get_uploads` | a `components/Uploads` object (calls `get_uploads` itself, then batches `videos.list` for the resources) |
| comments | `get_channel_comments` — channel-wide, `comments_rel` / `comments_rec` counts, keyed `{"relevance": [...], "time": [...]}` (and `comments_rel` still 400s — see `../../TODO.md`) | per-video via `Uploads.add_comments` — `comments_per_video` (relevance order) for the uploads a `comment_selector` callable picks (all uploads if none); keyed `{video_id: [threads]}` |
| `to_dict()` | `{"channel", "uploads", "comments"}` | `{"channel", "uploads"}` — comments live under `uploads` (`Uploads.to_dict()`) |

Both write `data/creator.json`, so whichever ran last wins.

## Per-file

### deprecated/creator.py

`get_creator(api_key, *, channel_id=None, handle=None, num_uploads=50, comments_rel=0, comments_rec=100, timeout=10.0, write_json=True)`

- The only public entry point outside `fetch/`. Returns the dict described above.
- Run it with `python -m yt_api.creator.deprecated.creator` (the `__main__` block fetches `@Agent00`).
- Calling `get_creator` raises a `DeprecationWarning` — use `Creator` instead.

### Creator.py

`Creator(api_key, *, channel_id=None, handle=None, channel_metadata=None, num_uploads=50, comment_selector=None, comments_per_video=10, timeout=10.0, write_json=True)`

- Same channel data, wrapped in an object. **`__init__` does the fetching** — constructing a `Creator` makes the API calls and returns a populated instance.
- `channel_metadata` (a `channels.list` resource dict) — pass it to **skip the `get_channels` call** and use it as `self.channel` verbatim. Bypasses the `channel_id` / `handle` guard (its `id` is still validated by the `resolved_id` check). `Creator`-only — `deprecated/creator.py` has no equivalent. Used by `prism_db` tasks that already hold the row from `channel_raw`.
- `comment_selector` is a callable `Sequence[str] -> Sequence[str]` — it receives the upload video-ID list and returns the subset to fetch comments for. Compose the `components/Uploads/selectors.py` helpers into it, e.g. `partial(first_n, n=20)` or `lambda ids: every_nth(first_n(ids, 20), 2)`. No selector → every upload; `comments_per_video=0` → skip comment fetching (call `creator.uploads.add_comments(...)` yourself later).
- Attributes: `id` (resolved channel ID), `channel`, `uploads` (an `Uploads` object from `components/Uploads/`, not the raw playlist-item list — index/iterate it for per-upload `Video`s). `comments` is a **read-only property** returning `self.uploads.comments` — `{video_id: [threads]}`, filled in `__init__` per the selector.
- Accessors for the fields the LLM step will want: `title`, `description`, `video_titles`, `created_date` (`snippet.publishedAt` truncated to `YYYY-MM-DD`), `thumbnail_url` (the channel avatar — `snippet.thumbnails` offers `default`/`medium`/`high`; we take the 88x88 `default`), plus the `statistics` counts `subscriber_count`, `view_count`, `video_count`. Built on the module-level `_str_field(source, *path)` helper, which walks nested dicts and returns `""` if any step is missing, so raw-API gaps degrade instead of raising. The count properties go through `_int_field`, which parses `_str_field`'s result (the API returns counts as strings) and gives `0` when the field is missing or non-numeric — how a channel hiding its subscriber count shows up. YouTube also rounds `subscriberCount` to 3 significant figures. `video_titles` drops empty titles, which is how `playlistItems` placeholders for deleted/private videos show up.
- `to_dict()` is what gets written to `data/creator.json` — `{"channel", "uploads"}`, where `uploads` is `Uploads.to_dict()` (`{"items", "resources", "comments"}`). No top-level `comments` key — the threads are under `uploads`. `__repr__` gives `Creator(id=..., title=..., uploads=N, comments=N)` (N comments = total across all fetched videos).
- Run it with `python -m yt_api.creator.Creator`.

New derived or computed fields belong here as properties over `_str_field` / `_int_field`, not in `deprecated/creator.py`.
