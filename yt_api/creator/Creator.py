"""A Creator object — one channel's metadata, uploads, and comments, collected on construction."""

from collections.abc import Callable, Sequence

from yt_api.creator.components.Uploads.Uploads import Uploads
from yt_api.fetch.channels import get_channels
from yt_api.utils import write_json as write_json_file


def _str_field(source: object, *path: str) -> str:
    """Dig a string out of nested dicts, returning "" if any step is missing."""
    current = source
    for key in path:
        if not isinstance(current, dict):
            return ""
        current = current.get(key)
    return current if isinstance(current, str) else ""


def _int_field(source: object, *path: str) -> int:
    """Dig a count out of nested dicts — the API returns them as strings.

    Returns 0 if the field is missing or non-numeric, which is how a channel
    hiding its subscriber count shows up.
    """
    value = _str_field(source, *path)
    return int(value) if value.isdigit() else 0


class Creator:
    """One channel's collected data, fetched on construction.

    Composes the existing ``fetch/`` entry points (pass exactly one of
    ``channel_id`` or ``handle``) and writes the combined result to
    ``data/creator.json`` — each sub-fetcher runs with ``write_json=False``,
    so their own data files are left alone.

    Pass ``channel_metadata`` (a ``channels.list`` resource) to skip the
    ``get_channels`` fetch and use it verbatim; its ``id`` stands in for
    ``channel_id`` / ``handle``.

    ``comments_per_video`` top-level comments are fetched per upload in
    relevance order, for the uploads picked by ``comment_selector`` — a callable
    taking the upload video-ID list and returning the subset to fetch for
    (compose the ``components/Uploads/selectors.py`` helpers). With no selector
    every upload is fetched; ``comments_per_video=0`` skips comment fetching.

    Raises ValueError if neither/both of channel_id/handle are given, or if the
    channel doesn't resolve. Raises httpx.HTTPStatusError on a non-2xx response.
    """

    def __init__(
        self,
        api_key: str,
        *,
        channel_id: str | None = None,
        handle: str | None = None,
        channel_metadata: dict[str, object] | None = None,
        num_uploads: int = 50,
        comment_selector: Callable[[Sequence[str]], Sequence[str]] | None = None,
        comments_per_video: int = 10,
        timeout: float = 10.0,
        write_json: bool = True,
    ) -> None:
        # channel_metadata is a channels.list resource passed in to skip the
        # fetch below; its id is validated further down, so it bypasses the guard.
        if channel_metadata is None and (channel_id is None) == (handle is None):
            raise ValueError("pass exactly one of channel_id or handle")

        if channel_metadata is not None:
            channel = channel_metadata
        else:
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
        # Downstream calls (Uploads) need an ID, not a handle.
        resolved_id = channel.get("id")
        if not isinstance(resolved_id, str):
            raise ValueError(f"channel {channel_id or handle} has no id")

        self.id = resolved_id
        self.channel = channel

        self.uploads = Uploads(
            resolved_id,
            api_key,
            num_uploads=num_uploads,
            timeout=timeout,
        )

        if comments_per_video:
            video_ids = self.uploads.video_ids
            targets = comment_selector(video_ids) if comment_selector else video_ids
            self.uploads.add_comments(targets, comments_per_video=comments_per_video)

        total_comments = sum(len(threads) for threads in self.comments.values())
        print(
            f"got creator {resolved_id}: {len(self.uploads)} uploads, {total_comments} comment threads"
        )

        if write_json:
            write_json_file(self.to_dict(), "creator.json")

    @property
    def comments(self) -> dict[str, list[dict[str, object]]]:
        """Per-video comment threads (``video_id -> threads``), held on the ``Uploads`` object.

        Filled in ``__init__`` for the uploads ``comment_selector`` picked (all
        of them with no selector); empty when ``comments_per_video=0``.
        """
        return self.uploads.comments

    @property
    def title(self) -> str:
        return _str_field(self.channel, "snippet", "title")

    @property
    def description(self) -> str:
        return _str_field(self.channel, "snippet", "description")

    @property
    def created_date(self) -> str:
        """The channel's creation date as ``YYYY-MM-DD`` — ``publishedAt`` without its time."""
        return _str_field(self.channel, "snippet", "publishedAt")[:10]

    @property
    def thumbnail_url(self) -> str:
        """The channel avatar. ``default`` is the 88x88 of default/medium/high."""
        return _str_field(self.channel, "snippet", "thumbnails", "default", "url")

    @property
    def subscriber_count(self) -> int:
        """0 when the channel hides it; the API rounds it to 3 significant figures."""
        return _int_field(self.channel, "statistics", "subscriberCount")

    @property
    def view_count(self) -> int:
        return _int_field(self.channel, "statistics", "viewCount")

    @property
    def video_count(self) -> int:
        return _int_field(self.channel, "statistics", "videoCount")

    @property
    def video_titles(self) -> list[str]:
        """Upload titles, skipping placeholder entries for deleted/private videos."""
        return self.uploads.titles

    def describe(self) -> None:
        """Print the channel's metadata, first 10 video titles, and a few comments per video."""
        print(f"\n{self!r}")

        print(f"\nid:          {self.id}")
        print(f"channel title:       {self.title}")
        print(f"channel description: {self.description[:200]}")
        print(f"channel created:     {self.created_date}")
        print(f"thumbnail url:   {self.thumbnail_url}")
        print(f"subscribers: {self.subscriber_count:,}")
        print(f"total videos:      {self.video_count:,}")
        print(f"total views:       {self.view_count:,}")

        print(f"\nvideo titles ({len(self.video_titles)}):")
        for title in self.video_titles[:10]:
            print(f"  - {title}")

        print(f"\ncomments fetched for {len(self.comments)} videos:")
        for video_id, threads in list(self.comments.items())[:5]:
            print(f"  {video_id} ({len(threads)}):")
            for thread in threads[:5]:
                text = _str_field(thread, "snippet", "topLevelComment", "snippet", "textOriginal")
                print(f"    - {text[:100]}")

    def to_dict(self) -> dict[str, object]:
        """What's written to ``data/creator.json``: the channel resource plus
        ``Uploads.to_dict()`` — whose ``comments`` key holds the per-video threads."""
        return {"channel": self.channel, "uploads": self.uploads.to_dict()}

    def __repr__(self) -> str:
        total_comments = sum(len(threads) for threads in self.comments.values())
        return (
            f"Creator(id={self.id!r}, title={self.title!r}, "
            f"uploads={len(self.uploads)}, comments={total_comments})"
        )


if __name__ == "__main__":
    import os
    from functools import partial

    from yt_api.creator.components.Uploads.selectors import first_n

    Creator(
        os.environ["YOUTUBE_API_KEY"],
        handle="@Agent00",
        comment_selector=partial(first_n, n=5),
    )
