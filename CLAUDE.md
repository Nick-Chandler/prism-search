# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

A tool to help users find new content creators fitting their content preferences through content-aware searches using social media APIs and LLMs.

Currently this repo only contains the YouTube Data API v3 fetching layer (`feature/yt-api` branch, in `yt_api/`); no search/LLM logic exists yet.

## Commands

There is no build step or test suite yet — scripts are run directly.

- Install dependencies: `pip install -r requirements.txt`
- Run the smoke test (from the project root): `python test.py`
- All fetches require `YOUTUBE_API_KEY` set in the environment (read via `os.environ["YOUTUBE_API_KEY"]`)
- Type checking: basedpyright, configured in `pyproject.toml` (`reportUnusedCallResult` disabled)

## Structure

- `yt_api/` — the YouTube Data API v3 fetching layer. See `yt_api/CLAUDE.md` for per-file usage, run commands, and the shared fetcher pattern.
- `test.py` — a manual smoke-test script (not pytest) that calls the fetchers and times the run with `time.perf_counter()`.
- `data/` — JSON output written by the fetchers.
- `scripts/` — mostly one-off/throwaway scripts, separate from the `yt_api/` fetching layer.

This file holds general project info. Implementation-specific guidance lives in CLAUDE.md files within each subdirectory — this repo is starting that pattern with `yt_api/CLAUDE.md`, and future subdirectories should follow it rather than growing this file.
