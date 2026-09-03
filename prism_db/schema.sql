-- Schema for storing collected Creator data (see Creator.py / Uploads.py).
--
-- Three tables: one row per channel, one row per upload, and channel_raw
-- holding the full channels.list resource per channel as raw JSON. Comments are
-- stored as a text[] of comment bodies on the video row (text only, no comment
-- metadata), not as their own table.

create table if not exists creators (
    channel_id       text primary key,          -- YouTube channel id ("UC...")
    title            text,
    description      text,
    published_at     timestamptz,               -- channel creation date
    thumbnail_url    text,                       -- 88x88 "default" avatar
    subscriber_count bigint,                     -- 0 when the channel hides it
    view_count       bigint,
    video_count      bigint,
    fetched_at       timestamptz not null default now()
);

create table if not exists videos (
    video_id     text primary key,              -- YouTube video id
    channel_id   text not null references creators (channel_id) on delete cascade,
    title        text,
    description  text,
    published_at timestamptz,
    view_count   bigint,
    like_count   bigint,
    duration     text,                          -- ISO 8601, e.g. "PT12M34S"
    comments     text[],                        -- top-level comment bodies, most recent first
    fetched_at   timestamptz not null default now()
);

create index if not exists videos_channel_id_idx on videos (channel_id);

-- The full channels.list resource, stored verbatim — the superset of the
-- flattened columns in `creators` above. ~3.5 KB of JSON per channel.
create table if not exists channel_raw (
    channel_id text primary key,
    metadata   jsonb
);
