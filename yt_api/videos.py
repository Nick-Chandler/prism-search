"""Fetch YouTube video metadata via the Data API v3 videos.list endpoint."""

from collections.abc import Iterable

import httpx

ENDPOINT = "https://www.googleapis.com/youtube/v3/videos"

PARTS = (
    "id",
    "snippet",
    "contentDetails",
    "status",
    "statistics",
    "topicDetails",
    "localizations",
)

MAX_IDS_PER_REQUEST = 50


def write_videos_json(videos: list[dict[str, object]]) -> None:
    """Write video resources to data/videos.json."""
    import json
    from pathlib import Path

    output = Path(__file__).parent.parent / "data" / "videos.json"
    output.write_text(json.dumps(videos, indent=2, ensure_ascii=False), encoding="utf-8")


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
        write_videos_json(results)
    return results


if __name__ == "__main__":
    import os

    ids = ["kMEglQEiR5A"]

    get_videos(ids, os.environ["YOUTUBE_API_KEY"])
