# CLAUDE.md

Guidance for working with files in `yt_api/` — the YouTube Data API v3 fetching layer.

**This file is a map.** It covers the layout, the shared conventions, and the things that apply
everywhere (run commands, quotas, tests). Per-file details live in each subfolder's own CLAUDE.md —
read the one for the layer you're working in.

## Which folder do I want?

| Folder | What lives there | Read |
| --- | --- | --- |
| `raw/` | One "dumb" function per HTTP call — params in, parsed JSON out. No batching, pagination, or validation. Takes an already-open `httpx.Client`. | [`raw/CLAUDE.md`](raw/CLAUDE.md) |
| `fetch/` | The public `get_*` entry points. Own validation, batching/pagination, input normalization, and JSON output. | [`fetch/CLAUDE.md`](fetch/CLAUDE.md) |
| `creator/` | A composition layer *above* `fetch/`. Wraps no endpoint of its own — calls existing `get_*` entry points and combines their output into one file. | [`creator/CLAUDE.md`](creator/CLAUDE.md) |

Rules of thumb for where a change belongs:

- Adding/altering the params of a single API request → `raw/`
- Anything about *how many* requests to make, or what counts as a valid input → `fetch/`
- Combining several resources into one shape for the LLM step → `creator/`

`fetch/` modules import their `_request_*` helpers from the matching `raw/` module: `raw/videos.py` ↔
`fetch/videos.py`, `raw/channels.py` ↔ `fetch/channels.py`. `raw/comments.py` is the exception —
its two helpers are split across `fetch/channels.py` (channel-wide comments) and `fetch/videos.py`
(per-video comments), since there is no `fetch/comments.py`.
`fetch/video_categories.py` has no `raw/` counterpart — its single request has no batching/pagination
logic to separate out, so the call stays inlined there.

## Run commands

Run every module here with `-m` from the project root — not as a bare file path. Each file does an
absolute intra-package import (`from yt_api.utils import ...`), which only resolves when the project
root is on `sys.path` (e.g. via `-m`, or another script run from the root, like `python -m scripts.test`):

- `python -m yt_api.fetch.videos`
- `python -m yt_api.fetch.channels`
- `python -m yt_api.fetch.video_categories`
- `python -m yt_api.creator.deprecated.creator`
- `python -m yt_api.creator.Creator`

`python yt_api/fetch/videos.py` (or any of the others, run as a bare path) fails with
`ModuleNotFoundError: No module named 'yt_api'`.

## Shared conventions

These hold across every resource — mirror them when adding a new one (e.g. playlists):

- `PARTS` — tuple of API `part` values requested by default, passed through as the `parts` kwarg. Lives in `fetch/`.
- `_request_<resource>...(client, ..., part_value, api_key[, hl])` — the single "dumb" HTTP call. Lives in `raw/`.
- `get_<resource>...()` — the public entry point: validation, batching/pagination, a one-line result count printed, and (when `write_json=True`, the default) a dump to `data/<file>.json`. Lives in `fetch/`.
- The `write_json` import from `utils.py` is aliased to `write_json_file` in every module that writes (`from yt_api.utils import write_json as write_json_file`) — each `get_*` function also has its own `write_json: bool` kwarg, so importing it under the same name would shadow that parameter inside the function body.

## utils.py

`write_json(data, filename)` — writes `data` (any JSON-serializable value: a list of resource dicts
from `fetch/`, a single dict from `creator/`) as indented JSON (`ensure_ascii=False`, so non-ASCII
text like translated titles isn't escaped) to `data/<filename>`, relative to the project root
(`Path(__file__).parent.parent`). Shared by every `get_*` fetcher.

## Tests

`../tests/` has one file per module: `test_videos.py`, `test_channels.py`,
`test_video_categories.py`, `test_creator.py`, `test_deprecated_creator.py`, `test_utils.py`.

They cover the "smart" logic in each `get_*` function — validation, batching, pagination — by
monkeypatching the layer below it to return canned data instead of hitting the network:

- Most `fetch/` tests patch the `_request_*` function **as imported into the `fetch/` module** (e.g. `yt_api.fetch.channels._request_channels_by_id`), not the `raw/` module.
- `test_video_categories.py` patches `httpx.Client.get` directly, since that module has no `_request_*` helper.
- `test_channels.py` patches `get_channels` itself for the `get_uploads` tests, since `get_uploads` is layered on top of it.
- `test_creator.py` / `test_deprecated_creator.py` do the same for their whole module — they patch all three composed `get_*` functions as imported into `yt_api.creator.Creator` / `yt_api.creator.deprecated.creator`.

This intentionally does not verify YouTube's actual response shape or field names — that's what
running `scripts/test.py` against the real API is for. When adding a new resource fetcher, mirror
this split: mock the layer below and test the logic you wrote, not the API itself.

Run with `pytest` (or `python -m pytest`) from the project root — `pyproject.toml` sets
`pythonpath = ["."]` so `yt_api` resolves either way.

## API quota limits

Current quotas for our Google Cloud project (default tier, all adjustable via console):

| Limit | Per day | Per minute |
| --- | --- | --- |
| Queries | 10,000 | 1,800,000 |
| Search queries | 100 | 100 |
| Video batch get stats queries | 10,000 | 600 |
| Video uploads | 100 | 100 |
| Queries per minute per user | — | 180,000 |

Keep these in mind when adding fetchers or writing scripts — the 10,000 queries/day cap is the one
that bites, and `search.list` is separately capped at 100/day, so avoid it where a cheaper endpoint
(e.g. resolving a channel by handle) will do.

## YouTube Data API v3 reference

- Overview / all resources: https://developers.google.com/youtube/v3/docs
- Videos: https://developers.google.com/youtube/v3/docs/videos/list
- Channels: https://developers.google.com/youtube/v3/docs/channels/list
- Playlist items: https://developers.google.com/youtube/v3/docs/playlistItems/list
- Video categories: https://developers.google.com/youtube/v3/docs/videoCategories/list
- Comment threads: https://developers.google.com/youtube/v3/docs/commentThreads/list
