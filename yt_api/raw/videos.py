"""Dumb single API call behind videos.list. No batching or validation."""

import httpx

ENDPOINT = "https://www.googleapis.com/youtube/v3/videos"


def _request_videos(
    client: httpx.Client,
    ids: list[str],
    part_value: str,
    api_key: str,
    hl: str | None,
) -> list[dict[str, object]]:
    """Call videos.list once for the given IDs. Does no batching or validation."""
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
