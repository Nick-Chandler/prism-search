# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

A tool to help users find new content creators fitting their content preferences through content-aware searches using social media APIs and LLMs. Youtube is the first platform but we may expand to others later

The goal is to gather core information about creator (channel description, video titles, comments, etc. This is NOT an exhaustive list and there WILL be more). This data will eventually feed it into an LLM that will try to understand the "essence" and the "vibe" of the channel and "distill" it. We will store this distilled information for each creator and implement a search functionality to match users to creators they might be interested in

Currently this repo only contains the YouTube Data API v3 fetching layer (`feature/yt-api` branch, in `yt_api/`); no search/LLM logic exists yet.

## Commands

There is no build step yet — scripts are run directly.

- Install dependencies: `pip install -r requirements.txt`
- Run the unit test suite: `pytest`
- Run the manual smoke test (from the project root): `python -m scripts.test`
- All fetches require `YOUTUBE_API_KEY` set in the environment (read via `os.environ["YOUTUBE_API_KEY"]`)
- Type checking: basedpyright, configured in `pyproject.toml` (`reportUnusedCallResult` disabled)

## Structure

- `yt_api/` — the YouTube Data API v3 fetching layer. See `yt_api/CLAUDE.md` for run commands, the layer map, and which of `raw/`, `fetch/`, `creator/` to look in — each of those has its own CLAUDE.md with per-file usage.
- `tests/` — pytest unit tests for `yt_api/`, one file per module, mocking the network layer (no API key or real HTTP calls needed).
- `prism_db/` — the local Postgres database for collected creator data: `schema.sql`, the Docker Compose setup that runs it, and `save.py` (`save_creator(conn, creator)`). See `prism_db/CLAUDE.md`.
- `data/` — JSON output written by the fetchers (gitignored).
- `scripts/` — helper scripts run against the real API, separate from the `yt_api/` fetching layer. `scripts/test.py` is a manual smoke test (not pytest) that calls the fetchers against the real API and times the run with `time.perf_counter()`; run it with `python -m scripts.test` from the project root.

This file holds general project info. Implementation-specific guidance lives in CLAUDE.md files within each subdirectory — this repo is starting that pattern with `yt_api/CLAUDE.md`, and future subdirectories should follow it rather than growing this file.
