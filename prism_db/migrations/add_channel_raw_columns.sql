-- Add the remaining raw-JSON columns to channel_raw (see ../schema.sql).
--
-- `metadata` already holds Creator.to_dict()["channel"]. This adds the three
-- blobs under its "uploads" key, plus a fetched_at stamp for parity with the
-- creators / videos tables.
--
-- Idempotent. Run against the running DB from the project root:
--   docker compose -f prism_db/docker-compose.yml exec -T db \
--       psql -U prism -d prism < prism_db/migrations/add_channel_raw_columns.sql

alter table channel_raw
    add column if not exists uploads    jsonb,       -- Uploads.items: playlistItem list, most recent first
    add column if not exists videos     jsonb,       -- Uploads.resources: {video_id: videos.list resource}
    add column if not exists comments   jsonb,       -- Uploads.comments: {video_id: [commentThread, ...]}
    add column if not exists fetched_at timestamptz not null default now();
