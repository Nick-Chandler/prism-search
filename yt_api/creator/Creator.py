"""A Creator object — one channel's metadata, uploads, and comments, collected on construction."""

from yt_api.fetch.channels import get_channel_comments, get_channels, get_uploads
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

    ``comments_rel`` and ``comments_rec`` are the number of comments to pull
    with relevance and time (recency) ordering respectively. A count of 0
    skips that request; the key is still present, holding an empty list.
    ``comments_rel`` must currently be 0 — see TODO.md.

    Raises ValueError if neither/both of channel_id/handle are given, if
    comments_rel is non-zero, or if the channel doesn't resolve.
    Raises httpx.HTTPStatusError on a non-2xx response.
    """

    def __init__(
        self,
        api_key: str,
        *,
        channel_id: str | None = None,
        handle: str | None = None,
        num_uploads: int = 50,
        comments_rel: int = 0,
        comments_rec: int = 100,
        timeout: float = 10.0,
        write_json: bool = True,
    ) -> None:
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

        self.id = resolved_id
        self.channel = channel

        self.uploads = get_uploads(
            api_key,
            channel_id=resolved_id,
            num_videos=num_uploads,
            timeout=timeout,
            write_json=False,
        )

        counts = {"relevance": comments_rel, "time": comments_rec}
        self.comments = {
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

        total_comments = sum(len(threads) for threads in self.comments.values())
        print(
            f"got creator {resolved_id}: {len(self.uploads)} uploads, {total_comments} comment threads"
        )

        if write_json:
            write_json_file(self.to_dict(), "creator.json")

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
        titles = (_str_field(item, "snippet", "title") for item in self.uploads)
        return [title for title in titles if title]

    def describe(self) -> None:
        """Print the channel's metadata, first 10 video titles, and first 10 comments per order."""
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

        for order, threads in self.comments.items():
            print(f"\n{order} comments ({len(threads)}):")
            for thread in threads[:10]:
                text = _str_field(thread, "snippet", "topLevelComment", "snippet", "textOriginal")
                print(f"  - {text[:100]}")

    def to_dict(self) -> dict[str, object]:
        """The same shape get_creator returns, and what's written to creator.json."""
        return {"channel": self.channel, "uploads": self.uploads, "comments": self.comments}

    def __repr__(self) -> str:
        total_comments = sum(len(threads) for threads in self.comments.values())
        return (
            f"Creator(id={self.id!r}, title={self.title!r}, "
            f"uploads={len(self.uploads)}, comments={total_comments})"
        )


if __name__ == "__main__":
    import os

    Creator(os.environ["YOUTUBE_API_KEY"], handle="@Agent00")
