"""Fetch top-level YouTube comments for a channel via the Data API v3 commentThreads.list endpoint."""

from collections.abc import Iterable

import httpx

from yt_api.raw.comments import _request_comments_by_channel, _request_comments_by_video
from yt_api.utils import write_json as write_json_file

PARTS = ("snippet",)

MAX_RESULTS_PER_PAGE = 100

ORDERS = ("relevance", "time")


def get_channel_comments(
    channel_id: str,
    api_key: str,
    *,
    num_comments: int = 100,
    parts: Iterable[str] = PARTS,
    order: str = "relevance",
    hl: str | None = None,
    timeout: float = 10.0,
    write_json: bool = True,
) -> list[dict[str, object]]:
    """Return up to num_comments top-level comment threads related to the given channel.

    This covers comments on the channel itself as well as comments on
    videos published by the channel, via the API's
    ``allThreadsRelatedToChannelId`` filter — no video IDs needed.

    ``order`` is the API's sort order — ``"relevance"`` (default) or
    ``"time"`` (newest first).

    Pages through results (``maxResults`` per page is capped at
    MAX_RESULTS_PER_PAGE by the API) until num_comments is reached or
    ``nextPageToken`` is exhausted, whichever comes first. For example,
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
            max_results = min(MAX_RESULTS_PER_PAGE, num_comments - len(results))
            items, page_token = _request_comments_by_channel(
                client, channel_id, part_value, api_key, page_token, max_results, hl, order
            )
            results.extend(items)
            if not page_token:
                break

    print(f"got {len(results)} comment thread results")

    if write_json:
        write_json_file(results, "comment_threads.json")
    return results


def get_video_comments(
    video_id: str,
    api_key: str,
    *,
    num_comments: int = 100,
    parts: Iterable[str] = PARTS,
    hl: str | None = None,
    timeout: float = 10.0,
    write_json: bool = True,
) -> list[dict[str, object]]:
    """Return up to num_comments top-level comment threads for the given video.

    Pages through results (``maxResults`` per page is capped at
    MAX_RESULTS_PER_PAGE by the API) until num_comments is reached or
    ``nextPageToken`` is exhausted, whichever comes first. For example,
    num_comments=332 makes three calls for 100 comments plus one call
    for 32.

    Raises httpx.HTTPStatusError on a non-2xx response.
    """
    part_value = ",".join(parts)
    results: list[dict[str, object]] = []

    with httpx.Client(timeout=timeout) as client:
        page_token: str | None = None
        while len(results) < num_comments:
            max_results = min(MAX_RESULTS_PER_PAGE, num_comments - len(results))
            items, page_token = _request_comments_by_video(
                client, video_id, part_value, api_key, page_token, max_results, hl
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

    channel_id = "UCh2aTKSbIyxpnOsbHsmV-ig"

    get_channel_comments(channel_id, os.environ["YOUTUBE_API_KEY"])
