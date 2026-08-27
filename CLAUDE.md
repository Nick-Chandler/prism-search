# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

A tool to help users find new content creators fitting their content preferences through content-aware searches using social media APIs and LLMs.

Currently this repo only contains the YouTube Data API v3 fetching layer (`feature/yt-api` branch); no search/LLM logic exists yet.

## Commands

There is no build step or test suite yet — scripts are run directly.

- Install dependencies: `pip install -r requirements.txt`
- Run a fetcher/script: `python yt_api/videos.py`, `python yt_api/channels.py`, `python test.py`
- All fetches require `YOUTUBE_API_KEY` set in the environment (read via `os.environ["YOUTUBE_API_KEY"]`)
- Type checking: basedpyright, configured in `pyproject.toml` (`reportUnusedCallResult` disabled)

`scripts/` is for mostly one-off/throwaway scripts — not part of the `videos.py`/`channels.py` fetcher pattern below.

## YouTube Data API v3 reference

- Overview / all resources: https://developers.google.com/youtube/v3/docs
- Videos: https://developers.google.com/youtube/v3/docs/videos/list
- Channels: https://developers.google.com/youtube/v3/docs/channels/list
- Video categories: https://developers.google.com/youtube/v3/docs/videoCategories/list
- Comment threads: https://developers.google.com/youtube/v3/docs/commentThreads/list

## Architecture

`yt_api/videos.py` and `yt_api/channels.py` each wrap one YouTube Data API v3 `list` endpoint (`videos`, `channels`) and follow the same internal shape — when adding a new resource fetcher (e.g. playlists), mirror this pattern rather than inventing a new one:

- `PARTS` — tuple of API `part` values requested by default, passed through as the `parts` kwarg
- `MAX_IDS_PER_REQUEST = 50` — the API's per-call ID limit
- `_request_<resource>_by_id(client, ids, part_value, api_key, hl)` — "dumb" single HTTP call, no batching or validation, takes an already-open `httpx.Client`
- `get_<resource>s(...)` — the public entry point. Owns validation and batching:
  - `auto_batching=False` (default): raises `ValueError` if the ID count exceeds `MAX_IDS_PER_REQUEST`, otherwise makes one request
  - `auto_batching=True`: splits IDs into chunks of `MAX_IDS_PER_REQUEST` and issues one request per chunk, extending results
  - `write_json=True` (default): calls a `write_<resource>s_json()` helper at the end that dumps results to `data/<resource>.json` (`ensure_ascii=False` so non-ASCII text like translated titles isn't escaped)
  - prints a one-line result count before returning

`yt_api/channels.py` additionally supports lookup by handle (e.g. `@KevinonYoutube`) via `forHandle`, since channels can be identified by ID or handle but not both:
- `channel_ids` and `handles` are mutually exclusive keyword-only params on `get_channels()` — exactly one must be passed (validated with a `ValueError` at the top of the function)
- Handle lookups cannot be batched by the API (`forHandle` accepts only one value per request, unlike `id`), so `_request_channel_by_handle()` is called once per handle in a loop regardless of `auto_batching`

`test.py` is a manual smoke-test script (not pytest) that calls both fetchers and times the run with `time.perf_counter()`.
