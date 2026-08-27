"""Fetch YouTube video category metadata via the Data API v3 videoCategories.list endpoint."""

from collections.abc import Iterable

import httpx

from yt_api.utils import write_json as write_json_file

ENDPOINT = "https://www.googleapis.com/youtube/v3/videoCategories"

PARTS = ("snippet",)


def get_video_categories(
    api_key: str,
    *,
    region_code: str = "US",
    hl: str = "en",
    parts: Iterable[str] = PARTS,
    timeout: float = 10.0,
    write_json: bool = True,
) -> list[dict[str, object]]:
    """Return video category resources for the given region.

    Raises httpx.HTTPStatusError on a non-2xx response.
    """
    params = {
        "part": ",".join(parts),
        "regionCode": region_code,
        "hl": hl,
        "key": api_key,
    }

    with httpx.Client(timeout=timeout) as client:
        response = client.get(ENDPOINT, params=params)
        response.raise_for_status()
        results: list[dict[str, object]] = response.json().get("items", [])

    print(f"got {len(results)} video category results")

    if write_json:
        write_json_file(results, "video_categories.json")
    return results


if __name__ == "__main__":
    import os

    get_video_categories(os.environ["YOUTUBE_API_KEY"])
