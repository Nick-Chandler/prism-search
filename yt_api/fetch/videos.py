"""Fetch YouTube video metadata via the Data API v3 videos.list endpoint."""

from collections.abc import Iterable

import httpx

from yt_api.raw.comments import _request_comments_by_video
from yt_api.raw.videos import _request_videos
from yt_api.utils import write_json as write_json_file

PARTS = (
    "id",
    "snippet",
    "contentDetails",
    "status",
    "statistics",
    "topicDetails",
    "localizations",
)

# commentThreads.list: top-level comments only — no `replies` part.
COMMENT_PARTS = ("snippet",)

MAX_IDS_PER_REQUEST = 50
COMMENTS_MAX_RESULTS_PER_PAGE = 100  # commentThreads.list per-page cap

ORDERS = ("relevance", "time")


def get_videos(
    video_ids: Iterable[str],
    api_key: str,
    *,
    parts: Iterable[str] = PARTS,
    hl: str | None = None,
    timeout: float = 10.0,
    write_json: bool = True,
    auto_batching: bool = False,
) -> list[dict[str, object]]:
    """Return video resources for the given IDs.

    The API accepts at most MAX_IDS_PER_REQUEST IDs per call. With
    ``auto_batching`` set, longer inputs are split into multiple requests.
    Otherwise, exceeding that limit raises a ValueError.

    IDs that don't resolve are silently omitted by the API — compare the
    returned ``id`` values against your input to detect misses.

    Raises httpx.HTTPStatusError on a non-2xx response.
    """
    ids = list(video_ids)
    if not auto_batching and len(ids) > MAX_IDS_PER_REQUEST:
        raise ValueError(
            f"got {len(ids)} video_ids, which exceeds MAX_IDS_PER_REQUEST ({MAX_IDS_PER_REQUEST}); pass auto_batching=True to split this into multiple requests"
        )

    part_value = ",".join(parts)
    results: list[dict[str, object]] = []

    with httpx.Client(timeout=timeout) as client:
        if auto_batching:
            for start in range(0, len(ids), MAX_IDS_PER_REQUEST):
                batch = ids[start : start + MAX_IDS_PER_REQUEST]
                batch_results = _request_videos(client, batch, part_value, api_key, hl)
                results.extend(batch_results)
        else:
            all_results = _request_videos(client, ids, part_value, api_key, hl)
            results.extend(all_results)

    print(f"got {len(results)} video results")

    if write_json:
        write_json_file(results, "videos.json")
    return results


def get_video_comments(
    video_id: str,
    api_key: str,
    *,
    num_comments: int = 100,
    parts: Iterable[str] = COMMENT_PARTS,
    order: str = "relevance",
    hl: str | None = None,
    timeout: float = 10.0,
    write_json: bool = True,
) -> list[dict[str, object]]:
    """Return up to num_comments top-level comment threads for the given video.

    ``order`` is the API's sort order — ``"relevance"`` (default) or
    ``"time"`` (newest first).

    Pages through results (``maxResults`` per page is capped at
    COMMENTS_MAX_RESULTS_PER_PAGE by the API) until num_comments is reached
    or ``nextPageToken`` is exhausted, whichever comes first. For example,
    num_comments=332 makes three calls for 100 comments plus one call
    for 32.

    Raises ValueError on an unknown order, httpx.HTTPStatusError on a non-2xx response.
    """
    if order not in ORDERS:
        raise ValueError(f"order must be one of {ORDERS}, got {order!r}")

    part_value = ",".join(parts)
    results: list[dict[str, object]] = []

    with httpx.Client(timeout=timeout) as client:
        page_token: str | None = None
        while len(results) < num_comments:
            max_results = min(COMMENTS_MAX_RESULTS_PER_PAGE, num_comments - len(results))
            items, page_token = _request_comments_by_video(
                client, video_id, part_value, api_key, page_token, max_results, hl, order
            )
            results.extend(items)
            if not page_token:
                break

    print(f"got {len(results)} comment thread results")

    if write_json:
        write_json_file(results, "comment_threads.json")
    return results


if __name__ == "__main__":
    import os

    ids = ["kMEglQEiR5A"]

    get_videos(ids, os.environ["YOUTUBE_API_KEY"])
