"""Dumb single API calls behind channels.list and playlistItems.list. No batching or validation."""

import httpx

ENDPOINT = "https://www.googleapis.com/youtube/v3/channels"
PLAYLIST_ITEMS_ENDPOINT = "https://www.googleapis.com/youtube/v3/playlistItems"


def _request_channels_by_id(
    client: httpx.Client,
    ids: list[str],
    part_value: str,
    api_key: str,
    hl: str | None,
) -> list[dict[str, object]]:
    """Call channels.list once for the given IDs. Does no batching or validation."""
    params = {
        "part": part_value,
        "id": ",".join(ids),
        "key": api_key,
    }
    if hl:
        params["hl"] = hl

    response = client.get(ENDPOINT, params=params)
    response.raise_for_status()
    return response.json().get("items", [])


def _request_channel_by_handle(
    client: httpx.Client,
    handle: str,
    part_value: str,
    api_key: str,
    hl: str | None,
) -> list[dict[str, object]]:
    """Call channels.list once for a single handle. The API doesn't support
    batching multiple handles in one request, unlike ``id``."""
    params = {
        "part": part_value,
        "forHandle": handle,
        "key": api_key,
    }
    if hl:
        params["hl"] = hl

    response = client.get(ENDPOINT, params=params)
    response.raise_for_status()
    return response.json().get("items", [])


def _request_playlist_items(
    client: httpx.Client,
    playlist_id: str,
    part_value: str,
    api_key: str,
    page_token: str | None,
    max_results: int,
) -> tuple[list[dict[str, object]], str | None]:
    """Call playlistItems.list once for the given playlist. Does no pagination or validation."""
    params = {
        "part": part_value,
        "playlistId": playlist_id,
        "maxResults": max_results,
        "key": api_key,
    }
    if page_token:
        params["pageToken"] = page_token

    response = client.get(PLAYLIST_ITEMS_ENDPOINT, params=params)
    response.raise_for_status()
    payload = response.json()
    items: list[dict[str, object]] = payload.get("items", [])
    next_page_token: str | None = payload.get("nextPageToken")
    return items, next_page_token
