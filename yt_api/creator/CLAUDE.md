# CLAUDE.md

`yt_api/creator/` — the composition layer above `fetch/`. See `../CLAUDE.md` for the layer map.

## What belongs here

Nothing in this folder makes an HTTP call or touches `raw/`. Each module calls existing `fetch/`
entry points (`get_channels`, `get_uploads`, `get_channel_comments`), each with `write_json=False`,
and combines their output into one shape — so a run touches **only** `data/creator.json` and leaves
`channels.json` / `uploads.json` / `comment_threads.json` alone.

This is the layer the LLM "distillation" step will read from, so it's where accessors for
channel-level text (title, description, video titles) belong.

Shared behaviour of both modules below — they take the same kwargs and the same guards:

- One channel per call — pass exactly one of `channel_id` / `handle` (raises `ValueError` otherwise). A handle is resolved to its channel ID first, since `get_channel_comments` accepts IDs only.
- Raises `ValueError` if the channel doesn't resolve or has no `id`.
- `comments_rel` / `comments_rec` are the comment counts for relevance and time (recency) ordering. A count of `0` **skips that request entirely**; the key stays present holding `[]`, so the output shape is constant. Defaults pull 100 recency comments and no relevance ones.
- **`comments_rel` must be 0 for now** — a non-zero value raises `ValueError` before any request goes out. The API rejects `order=relevance` on the channel-wide filter with a 400; see `../../TODO.md`.
- Output shape: `{"channel": {...}, "uploads": [...], "comments": {"relevance": [...], "time": [...]}}` — a **dict**, unlike every `fetch/` entry point, which returns a list.
- Quota cost at defaults is **4 units**: 2 x `channels.list` (see `../../TODO.md` — one is a redundant re-resolve inside `get_uploads`), 1 x `playlistItems.list`, 1 x `commentThreads.list`. Each 100 extra comments or 50 extra uploads adds a unit.

## Two parallel implementations

`creator.py` and `Creator_obj.py` are the **same collection written twice** — a function returning a
dict, and an object. Neither imports the other; they are deliberate duplicates, not wrapper and
wrappee. Guards, defaults, and the fetch sequence have to be changed in **both**, and both have
their own test file. `../../TODO.md` tracks retiring one (most likely `creator.py`, with
`get_creator` becoming `Creator(...).to_dict()`).

Both write `data/creator.json`, so whichever ran last wins.

## Per-file

### creator.py

`get_creator(api_key, *, channel_id=None, handle=None, num_uploads=50, comments_rel=0, comments_rec=100, timeout=10.0, write_json=True)`

- The only public entry point outside `fetch/`. Returns the dict described above.
- Run it with `python -m yt_api.creator.creator` (the `__main__` block fetches `@Agent00`).

### Creator_obj.py

`Creator(api_key, *, channel_id=None, handle=None, num_uploads=50, comments_rel=0, comments_rec=100, timeout=10.0, write_json=True)`

- Same data, wrapped in an object. **`__init__` does the fetching** — constructing a `Creator` makes the API calls and returns a populated instance.
- Attributes: `id` (resolved channel ID), `channel`, `uploads`, `comments` (the `{"relevance": [...], "time": [...]}` dict).
- Accessors for the fields the LLM step will want: `title`, `description`, `video_titles`. All built on the module-level `_str_field(source, *path)` helper, which walks nested dicts and returns `""` if any step is missing, so raw-API gaps degrade instead of raising. `video_titles` drops empty titles, which is how `playlistItems` placeholders for deleted/private videos show up.
- `to_dict()` returns the same shape `get_creator` does, and is what gets written to `data/creator.json`. `__repr__` gives `Creator(id=..., title=..., uploads=N, comments=N)`.
- Run it with `python -m yt_api.creator.Creator_obj`.

New derived or computed fields belong here as properties over `_str_field`, not in `creator.py`.
