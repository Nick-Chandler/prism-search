"""Fetch YouTube channel metadata via the Data API v3 channels.list endpoint."""

from collections.abc import Iterable

import httpx

ENDPOINT = "https://www.googleapis.com/youtube/v3/channels"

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

MAX_IDS_PER_REQUEST = 50


def write_channels_json(channels: list[dict[str, object]]) -> None:
    """Write channel resources to data/channels.json."""
    import json
    from pathlib import Path

    output = Path(__file__).parent.parent / "data" / "channels.json"
    output.write_text(json.dumps(channels, indent=2, ensure_ascii=False), encoding="utf-8")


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
        write_channels_json(results)
    return results


if __name__ == "__main__":
    import os

    ids = ["UCh2aTKSbIyxpnOsbHsmV-ig"]

    get_channels(os.environ["YOUTUBE_API_KEY"], channel_ids=ids)
