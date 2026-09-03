# CLAUDE.md

`prism_db/` — the local Postgres database for collected creator data: the schema and the Docker
setup that runs it. See the root `../CLAUDE.md` for the project overview.

The read/write layer (`save.py`, `retrieve.py`, `scripts/`) was removed and will be rebuilt later.
The only Python left is `migrations/` — one-off `create table if not exists` scripts.

## Why it's a separate top-level folder

Kept out of `yt_api/` on purpose, and meant to stay that way when DB code returns:

- `yt_api/` is the YouTube fetching layer — adding a DB driver to its import graph would broaden
  that scope. `prism_db/` owns the DB deps (`SQLAlchemy` Core over `psycopg`).
- Dependency direction: storage code imports from `yt_api/` (e.g. `Creator`), never the reverse.
  `yt_api/` stays unaware the database exists.
- DB code lives next to the `schema.sql` it's coupled to — a column change touches one folder.

## Files

| File | What it is |
| --- | --- |
| `schema.sql` | All three tables. Auto-run **once**, on the container's first init (see below). |
| `docker-compose.yml` | A `postgres:17` container, `prism-db`, on host port `5432`, data in the `prism-pgdata` named volume. |
| `migrations/` | One-off DDL scripts (SQLAlchemy Core) to apply a schema change to a **running** DB without a `down -v` wipe. Each is idempotent (`Table.create(engine, checkfirst=True)`) and reads the DB URL from `$PRISM_DB_URL`. `create_id_channel_table.py` adds `channel_raw`. Run with `python -m prism_db.migrations.<name>` from the project root. Add the same change to `schema.sql` too, or a fresh volume won't have it. |

No `__init__.py` — `prism_db` is a namespace package like `yt_api`. Modules run with `-m` from the
**project root** (`python -m prism_db.migrations.<name>`).

## The Docker DB

**First, create `prism_db/.env`** (gitignored) — Compose reads the container's creds from it:

```
POSTGRES_USER=prism
POSTGRES_PASSWORD=<a strong password, e.g. from `python -m scripts.gen_password 32`>
POSTGRES_DB=prism
```

Run from `prism_db/` (or add `-f prism_db/docker-compose.yml` from the root):

| Action | Command |
| --- | --- |
| Start | `docker compose up -d` |
| SQL shell | `docker compose exec db psql -U prism -d prism` |
| Stop (keep data) | `docker compose stop` |
| Wipe + rebuild (re-runs `schema.sql`) | `docker compose down -v` then `up -d` |

- Connection string: `postgresql+psycopg://<POSTGRES_USER>:<POSTGRES_PASSWORD>@localhost:5432/prism`.
  The Python here **requires** it in `$PRISM_DB_URL` — there's no fallback. A bare `postgresql://`
  scheme is rewritten to `postgresql+psycopg://` automatically.
- `schema.sql` is mounted into `/docker-entrypoint-initdb.d/` and runs **only when the data volume
  is empty**. Editing it later does nothing until `down -v` + `up`, or you run the new statements
  by hand in the SQL shell.

## schema.sql

Three tables — **no comments table**:

- `creators` — keyed on the YouTube `channel_id`. Columns map to the `Creator` accessors
  (`title`, `description`, `created_date` → `published_at`, `thumbnail_url`, the three
  `statistics` counts).
- `videos` — keyed on `video_id`, `channel_id` FK to `creators` with `on delete cascade`.
  Columns map to the `Uploads` `Video` fields. `comments text[]` holds **only the comment text
  bodies**, most-recent-first — no author, timestamps, or IDs.
- `channel_raw` — `channel_id` + `metadata jsonb`, the full `channels.list` resource stored
  verbatim (a superset of the flattened `creators` columns). ~3.5 KB JSON/channel; ~50k channels
  lands around 75–100 MB with Postgres's default compression.
- `fetched_at timestamptz default now()` on `creators` / `videos` — freshness stamp, refreshed on
  every upsert.
- One index: `videos_channel_id_idx` for "all uploads for a channel".

Storage estimate for reference: ~50k creators × 50 uploads × 10 comments/video ≈ **~5 GB** (the
`comments` arrays dominate; see the sizing discussion in git history).
