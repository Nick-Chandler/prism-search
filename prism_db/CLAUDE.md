# CLAUDE.md

`prism_db/` — the local Postgres database for collected creator data: the schema, the Docker
setup that runs it, and the one function that writes to it. See the root `../CLAUDE.md` for the
project overview.

## Why it's a separate top-level folder

Kept out of `yt_api/` on purpose:

- `yt_api/` is the YouTube fetching layer — adding a DB driver to its import graph would broaden
  that scope. `prism_db/` owns `psycopg` instead.
- Dependency direction: `save.py` imports `Creator` (storage depends on the domain object), never
  the reverse. `yt_api/` stays unaware the database exists.
- DB code lives next to the `schema.sql` it's coupled to — a column change touches one folder.

## Files

| File | What it is |
| --- | --- |
| `schema.sql` | The two tables. Auto-run **once**, on the container's first init (see below). |
| `docker-compose.yml` | A `postgres:17` container, `prism-db`, on host port `5432`, data in the `prism-pgdata` named volume. |
| `save.py` | `save_creator(conn, creator)` — upsert a `Creator` + its uploads. `python -m prism_db.save` for a live smoke test. |
| `retrieve.py` | Read helpers taking an open `psycopg.Connection`: `creator_count(conn)`, `video_count(conn)` — row counts for `creators` / `videos`. |
| `scripts/` | Manual dev scripts, run against the real API + live DB. `save_example.py` and `delete_example.py` write / remove one example creator (`_example.py` holds the shared handle). `counts.py` prints the `creators` / `videos` row counts (no API key needed). `python -m prism_db.scripts.<name>`. |

No `__init__.py` — `prism_db` is a namespace package like `yt_api`. Run modules with `-m` from the
**project root** (`python -m prism_db.save`); a bare `python prism_db/save.py` fails to resolve the
`yt_api` import.

## The Docker DB

Run from `prism_db/` (or add `-f prism_db/docker-compose.yml` from the root):

| Action | Command |
| --- | --- |
| Start | `docker compose up -d` |
| SQL shell | `docker compose exec db psql -U prism -d prism` |
| Stop (keep data) | `docker compose stop` |
| Wipe + rebuild (re-runs `schema.sql`) | `docker compose down -v` then `up -d` |

- Connection string: `postgresql://prism:prism@localhost:5432/prism` (hard-coded local creds —
  fine for a local-only DB, don't reuse network-exposed).
- `schema.sql` is mounted into `/docker-entrypoint-initdb.d/` and runs **only when the data volume
  is empty**. Editing it later does nothing until `down -v` + `up`, or you run the new statements
  by hand in the SQL shell.

## schema.sql

Two tables, one row per channel and one per upload — **no comments table**:

- `creators` — keyed on the YouTube `channel_id`. Columns map to the `Creator` accessors
  (`title`, `description`, `created_date` → `published_at`, `thumbnail_url`, the three
  `statistics` counts).
- `videos` — keyed on `video_id`, `channel_id` FK to `creators` with `on delete cascade`.
  Columns map to the `Uploads` `Video` fields. `comments text[]` holds **only the comment text
  bodies**, most-recent-first — no author, timestamps, or IDs.
- `fetched_at timestamptz default now()` on both — freshness stamp, refreshed on every upsert.
- One index: `videos_channel_id_idx` for "all uploads for a channel".

Storage estimate for reference: ~50k creators × 50 uploads × 10 comments/video ≈ **~5 GB** (the
`comments` arrays dominate; see the sizing discussion in git history).

## save.py

`save_creator(conn: psycopg.Connection, creator: Creator) -> None`

- Upserts the `creators` row from the accessors, then one `videos` row per `creator.uploads`
  entry (iterating the `Uploads` object yields `Video`s). One `conn.transaction()` — a failure
  part-way leaves the DB untouched.
- `insert ... on conflict (channel_id / video_id) do update` — re-saving the same creator updates
  rows in place and bumps `fetched_at`. Idempotent.
- `_comment_bodies(threads)` pulls `snippet.topLevelComment.snippet.textOriginal` from each thread
  for the `text[]` column, dropping threads without text.
- `""` from an accessor → `NULL` for the `timestamptz` columns (`published_at`); `text` columns
  take `""` as-is.
- `__main__`: `python -m prism_db.save` fetches `@Agent00` and writes to `$DATABASE_URL`
  (default = the local compose DSN). Note it builds a default `Creator` — no `comment_selector` —
  so it spends **~54 YouTube quota units** (one `commentThreads.list` per upload). Pass a selector
  in real callers.

## Tests

No pytest coverage — `save.py` isn't collected (not `test_*.py`) and the fetch-layer tests don't
touch it. It's verified by running `python -m prism_db.save` (or a stub `Creator`) against the
live container. `requirements.txt` carries `psycopg[binary]`.
