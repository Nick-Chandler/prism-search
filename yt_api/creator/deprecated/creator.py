"""Deprecated: fetch a creator's full profile — metadata, uploads, and comments — in one call.

Superseded by the ``Creator`` class in ``yt_api/creator/Creator.py``, which returns
the same data as an object. Kept only until callers have moved over.
"""

import warnings

from yt_api.fetch.channels import get_channel_comments, get_channels, get_uploads
from yt_api.utils import write_json as write_json_file


def get_creator(
    api_key: str,
    *,
    channel_id: str | None = None,
    handle: str | None = None,
    num_uploads: int = 50,
    comments_rel: int = 0,
    comments_rec: int = 100,
    timeout: float = 10.0,
    write_json: bool = True,
) -> dict[str, object]:
    """Return one channel's metadata, uploads, and comments as a single dict.

    Composes the existing ``fetch/`` entry points (pass exactly one of
    ``channel_id`` or ``handle``) and writes the combined result to
    ``data/creator.json`` — each sub-fetcher runs with ``write_json=False``,
    so their own data files are left alone.

    ``comments_rel`` and ``comments_rec`` are the number of comments to pull
    with relevance and time (recency) ordering respectively. A count of 0
    skips that request; the key is still present, holding an empty list.
    ``comments_rel`` must currently be 0 — see TODO.md.

    Raises ValueError if neither/both of channel_id/handle are given, if
    comments_rel is non-zero, or if the channel doesn't resolve.
    Raises httpx.HTTPStatusError on a non-2xx response.

    Deprecated — use ``yt_api.creator.Creator.Creator`` instead.
    """
    warnings.warn(
        "get_creator is deprecated; use yt_api.creator.Creator.Creator instead",
        DeprecationWarning,
        stacklevel=2,
    )

    if (channel_id is None) == (handle is None):
        raise ValueError("pass exactly one of channel_id or handle")

    if comments_rel:
        raise ValueError(
            "fetching comments by relevance appears to be broken; for now only time/recency ordering works, so pass comments_rec instead"
        )

    channels = get_channels(
        api_key,
        channel_ids=[channel_id] if channel_id is not None else None,
        handles=[handle] if handle is not None else None,
        timeout=timeout,
        write_json=False,
    )
    if not channels:
        raise ValueError(f"channel not found: {channel_id or handle}")

    channel = channels[0]
    # Downstream calls need an ID — get_channel_comments doesn't take a handle.
    resolved_id = channel.get("id")
    if not isinstance(resolved_id, str):
        raise ValueError(f"channel {channel_id or handle} has no id")

    uploads = get_uploads(
        api_key,
        channel_id=resolved_id,
        num_videos=num_uploads,
        timeout=timeout,
        write_json=False,
    )

    counts = {"relevance": comments_rel, "time": comments_rec}
    comments = {
        order: get_channel_comments(
            resolved_id,
            api_key,
            num_comments=count,
            order=order,
            timeout=timeout,
            write_json=False,
        )
        if count
        else []
        for order, count in counts.items()
    }

    creator = {"channel": channel, "uploads": uploads, "comments": comments}

    total_comments = sum(len(threads) for threads in comments.values())
    print(f"got creator {resolved_id}: {len(uploads)} uploads, {total_comments} comment threads")

    if write_json:
        write_json_file(creator, "creator.json")
    return creator


if __name__ == "__main__":
    import os

    get_creator(os.environ["YOUTUBE_API_KEY"], handle="@Agent00")
