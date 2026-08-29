"""Dumb single API calls behind commentThreads.list. No pagination or validation."""

import httpx

ENDPOINT = "https://www.googleapis.com/youtube/v3/commentThreads"


def _request_comments_by_channel(
    client: httpx.Client,
    channel_id: str,
    part_value: str,
    api_key: str,
    page_token: str | None,
    max_results: int,
    hl: str | None,
    order: str,
) -> tuple[list[dict[str, object]], str | None]:
    """Call commentThreads.list once for the given channel. Does no pagination or validation."""
    params = {
        "part": part_value,
        "allThreadsRelatedToChannelId": channel_id,
        "maxResults": max_results,
        "order": order,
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


def _request_comments_by_video(
    client: httpx.Client,
    video_id: str,
    part_value: str,
    api_key: str,
    page_token: str | None,
    max_results: int,
    hl: str | None,
    order: str,
) -> tuple[list[dict[str, object]], str | None]:
    """Call commentThreads.list once for the given video. Does no pagination or validation."""
    params = {
        "part": part_value,
        "videoId": video_id,
        "maxResults": max_results,
        "order": order,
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
