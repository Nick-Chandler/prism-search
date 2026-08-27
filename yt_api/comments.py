"""Fetch top-level YouTube comments for a channel via the Data API v3 commentThreads.list endpoint."""

from collections.abc import Iterable

import httpx

ENDPOINT = "https://www.googleapis.com/youtube/v3/commentThreads"

PARTS = ("snippet",)

MAX_RESULTS_PER_PAGE = 100


def write_comment_threads_json(comment_threads: list[dict[str, object]]) -> None:
    """Write comment thread resources to data/comment_threads.json."""
    import json
    from pathlib import Path

    output = Path(__file__).parent.parent / "data" / "comment_threads.json"
    output.write_text(json.dumps(comment_threads, indent=2, ensure_ascii=False), encoding="utf-8")


def _request_comment_threads_by_channel(
    client: httpx.Client,
    channel_id: str,
    part_value: str,
    api_key: str,
    page_token: str | None,
    max_results: int,
    hl: str | None,
) -> tuple[list[dict[str, object]], str | None]:
    """Call commentThreads.list once for the given channel. Does no pagination or validation."""
    params = {
        "part": part_value,
        "allThreadsRelatedToChannelId": channel_id,
        "maxResults": max_results,
        "key": api_key,
    }
    if page_token:
        params["pageToken"] = page_token
    if hl:
        params["hl"] = hl

    response = client.get(ENDPOINT, params=params)
    response.raise_for_status()
    payload = response.json()
    items: list[dict[str, object]] = payload.get("items", [])
    next_page_token: str | None = payload.get("nextPageToken")
    return items, next_page_token


def _request_comment_threads_by_video(
    client: httpx.Client,
    video_id: str,
    part_value: str,
    api_key: str,
    page_token: str | None,
    max_results: int,
    hl: str | None,
) -> tuple[list[dict[str, object]], str | None]:
    """Call commentThreads.list once for the given video. Does no pagination or validation."""
    params = {
        "part": part_value,
        "videoId": video_id,
        "maxResults": max_results,
        "key": api_key,
    }
    if page_token:
        params["pageToken"] = page_token
    if hl:
        params["hl"] = hl

    response = client.get(ENDPOINT, params=params)
    response.raise_for_status()
    payload = response.json()
    items: list[dict[str, object]] = payload.get("items", [])
    next_page_token: str | None = payload.get("nextPageToken")
    return items, next_page_token


def get_comment_threads(
    channel_id: str,
    api_key: str,
    *,
    num_comments: int = 100,
    parts: Iterable[str] = PARTS,
    hl: str | None = None,
    timeout: float = 10.0,
    write_json: bool = True,
) -> list[dict[str, object]]:
    """Return up to num_comments top-level comment threads related to the given channel.

    This covers comments on the channel itself as well as comments on
    videos published by the channel, via the API's
    ``allThreadsRelatedToChannelId`` filter — no video IDs needed.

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
            items, page_token = _request_comment_threads_by_channel(
                client, channel_id, part_value, api_key, page_token, max_results, hl
            )
            results.extend(items)
            if not page_token:
                break

    print(f"got {len(results)} comment thread results")

    if write_json:
        write_comment_threads_json(results)
    return results


def get_comment_threads_for_video(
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
            items, page_token = _request_comment_threads_by_video(
                client, video_id, part_value, api_key, page_token, max_results, hl
            )
            results.extend(items)
            if not page_token:
                break

    print(f"got {len(results)} comment thread results")

    if write_json:
        write_comment_threads_json(results)
    return results


if __name__ == "__main__":
    import os

    channel_id = "UCh2aTKSbIyxpnOsbHsmV-ig"

    get_comment_threads(channel_id, os.environ["YOUTUBE_API_KEY"])
