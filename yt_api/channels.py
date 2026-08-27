"""Fetch YouTube channel metadata via the Data API v3 channels.list endpoint."""

from collections.abc import Iterable

import httpx

from yt_api.utils import write_json as write_json_file

ENDPOINT = "https://www.googleapis.com/youtube/v3/channels"
PLAYLIST_ITEMS_ENDPOINT = "https://www.googleapis.com/youtube/v3/playlistItems"

PARTS = (
    "id",
    "snippet",
    "contentDetails",
    "statistics",
    "topicDetails",
    "status",
    "brandingSettings",
    "localizations",
)

# snippet -> title/description/position/resourceId.videoId; contentDetails -> videoId + videoPublishedAt
UPLOADS_PARTS = ("snippet", "contentDetails")

MAX_IDS_PER_REQUEST = 50
MAX_RESULTS_PER_PAGE = 50  # playlistItems.list per-page cap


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


def get_channels(
    api_key: str,
    *,
    channel_ids: Iterable[str] | None = None,
    handles: Iterable[str] | None = None,
    parts: Iterable[str] = PARTS,
    hl: str | None = None,
    timeout: float = 10.0,
    write_json: bool = True,
    auto_batching: bool = False,
) -> list[dict[str, object]]:
    """Return channel resources for the given IDs or handles (e.g. ``@KevinonYoutube``).

    Pass exactly one of ``channel_ids`` or ``handles``.

    ``channel_ids`` accepts at most MAX_IDS_PER_REQUEST per call. With
    ``auto_batching`` set, longer inputs are split into multiple requests.
    Otherwise, exceeding that limit raises a ValueError.

    ``handles`` are looked up one at a time — the API doesn't support
    batching handle lookups the way it does IDs.

    IDs/handles that don't resolve are silently omitted by the API — compare
    the returned ``id`` values against your input to detect misses.

    Raises httpx.HTTPStatusError on a non-2xx response.
    """
    if (channel_ids is None) == (handles is None):
        raise ValueError("pass exactly one of channel_ids or handles")

    part_value = ",".join(parts)
    results: list[dict[str, object]] = []

    if channel_ids is not None:
        ids = list(channel_ids)
        if not auto_batching and len(ids) > MAX_IDS_PER_REQUEST:
            raise ValueError(
                f"got {len(ids)} channel_ids, which exceeds MAX_IDS_PER_REQUEST ({MAX_IDS_PER_REQUEST}); pass auto_batching=True to split this into multiple requests"
            )

        with httpx.Client(timeout=timeout) as client:
            if auto_batching:
                for start in range(0, len(ids), MAX_IDS_PER_REQUEST):
                    batch = ids[start : start + MAX_IDS_PER_REQUEST]
                    batch_results = _request_channels_by_id(client, batch, part_value, api_key, hl)
                    results.extend(batch_results)
            else:
                all_results = _request_channels_by_id(client, ids, part_value, api_key, hl)
                results.extend(all_results)
    else:
        assert handles is not None
        with httpx.Client(timeout=timeout) as client:
            for handle in handles:
                handle_results = _request_channel_by_handle(client, handle, part_value, api_key, hl)
                results.extend(handle_results)

    print(f"got {len(results)} channel results")

    if write_json:
        write_json_file(results, "channels.json")
    return results


def get_uploads(
    api_key: str,
    *,
    channel_id: str | None = None,
    handle: str | None = None,
    num_videos: int = 100,
    parts: Iterable[str] = UPLOADS_PARTS,
    hl: str | None = None,
    timeout: float = 10.0,
    write_json: bool = True,
) -> list[dict[str, object]]:
    """Return up to num_videos upload entries for a single channel.

    Looks up the channel via ``get_channels`` (pass exactly one of
    ``channel_id`` or ``handle``), reads its auto-generated "uploads"
    playlist ID, and pages ``playlistItems.list`` for it.

    Pages until num_videos is reached or ``nextPageToken`` is exhausted,
    whichever comes first — same pattern as ``comments.py``.

    Raises ValueError if neither/both of channel_id/handle are given, if the
    channel doesn't resolve, or if it has no uploads playlist.
    Raises httpx.HTTPStatusError on a non-2xx response.
    """
    if (channel_id is None) == (handle is None):
        raise ValueError("pass exactly one of channel_id or handle")

    channels = get_channels(
        api_key,
        channel_ids=[channel_id] if channel_id is not None else None,
        handles=[handle] if handle is not None else None,
        hl=hl,
        timeout=timeout,
        write_json=False,
    )
    if not channels:
        raise ValueError(f"channel not found: {channel_id or handle}")

    channel = channels[0]
    content_details = channel.get("contentDetails", {})
    related = content_details.get("relatedPlaylists", {}) if isinstance(content_details, dict) else {}
    uploads_playlist_id = related.get("uploads") if isinstance(related, dict) else None
    if not isinstance(uploads_playlist_id, str):
        raise ValueError(f"channel {channel.get('id')!r} has no uploads playlist")

    part_value = ",".join(parts)
    # playlistItems includes placeholder entries for deleted/private videos; left in on purpose.
    items: list[dict[str, object]] = []

    with httpx.Client(timeout=timeout) as client:
        page_token: str | None = None
        while len(items) < num_videos:
            max_results = min(MAX_RESULTS_PER_PAGE, num_videos - len(items))
            page_items, page_token = _request_playlist_items(
                client, uploads_playlist_id, part_value, api_key, page_token, max_results
            )
            items.extend(page_items)
            if not page_token:
                break

    print(f"got {len(items)} upload results")

    if write_json:
        write_json_file(items, "uploads.json")
    return items


if __name__ == "__main__":
    import os

    ids = ["UCh2aTKSbIyxpnOsbHsmV-ig"]

    get_channels(os.environ["YOUTUBE_API_KEY"], channel_ids=ids)
