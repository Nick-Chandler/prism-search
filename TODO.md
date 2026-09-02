# TODO

Deferred work — things we chose not to do yet, with the reasoning.

## Re-enable relevance-ordered channel comments

`commentThreads.list` returns `400 processingFailure` for **every** request that combines
`order=relevance` with the `allThreadsRelatedToChannelId` filter. Verified deterministic:
3 different channels, 2 attempts each, all 400 — while `order=time` returned 200 every time.
The same `order=relevance` works fine against the `videoId` filter, so the restriction is
specific to the channel-wide filter.

Google doesn't document this — the [docs](https://developers.google.com/youtube/v3/docs/commentThreads/list)
list `relevance` as a valid `order` with no caveat, and the `processingFailure` error text
points at "the request body", which a GET doesn't have.

Because of this, `get_creator` (`deprecated/creator.py`) currently **raises** if `comments_rel` is
non-zero, and defaults it to 0. Drop the guard and restore a sensible default if Google ever fixes
it. `Creator` has already moved off the channel-wide filter entirely — it fetches comments per
video via `Uploads.add_comments` (`get_video_comments`, where `order=relevance` works), so it has
no `comments_rel` / `comments_rec` kwargs.

Related: `get_channel_comments` in `yt_api/fetch/channels.py` still defaults to
`order="relevance"`, which means its own default path 400s — so `scripts/test.py` is broken
as it stands. Decide whether `order` belongs on that function
at all (the channel filter only ever supports `time`) or should just default to `time`.

If relevance ordering matters, the workaround is to fetch per-video via `get_video_comments`,
where `order=relevance` genuinely works.

## `deprecated/creator.py` and `Creator.py` duplicate the same fetching logic

`get_creator` (`yt_api/creator/deprecated/creator.py`) and `Creator.__init__`
(`yt_api/creator/Creator.py`) started as parallel implementations of the same collection — neither
calls the other. They have since **diverged** (uploads object, per-video comments, `to_dict()`
shape — see `yt_api/creator/CLAUDE.md`); only the channel-resolution guards are still meant to
match, and those must be changed in **both** files, each with its own test file.

Decide whether to retire one (most likely `deprecated/creator.py`) now that keeping them in sync
is mostly moot, or finish pulling them apart.

## Avoid the redundant channel lookup in `get_creator`

`yt_api/creator/deprecated/creator.py:get_creator` resolves the channel once for its metadata, then calls
`get_uploads`, which resolves it again internally. That's 2 `channels.list` units where 1 would
do — a quarter of the call's 4-unit default quota cost.

Two ways to fix it:

- let `get_uploads` accept an already-resolved channel dict, or
- have `get_creator` read `contentDetails.relatedPlaylists.uploads` off the metadata it already
  has and page `playlistItems` itself.

Left alone for now to keep `deprecated/creator.py` simple and avoid duplicating `get_uploads`' logic.
