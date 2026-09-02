"""An Uploads object — a channel's uploads playlist as one collection."""

from collections.abc import Iterable, Iterator

import httpx

from yt_api.fetch.channels import get_uploads
from yt_api.fetch.videos import PARTS as VIDEO_PARTS
from yt_api.fetch.videos import get_video_comments, get_videos


def _is_livestream(resource: dict[str, object]) -> bool:
    """True if the video is or was a live broadcast (premieres included).

    ``videos.list`` returns ``liveStreamingDetails`` only for upcoming, live, or
    completed live broadcasts, and it stays on the archived VOD — so its presence
    is the reliable signal. ``snippet.liveBroadcastContent`` resets to ``"none"``
    once a stream ends and can't catch past streams.
    """
    return "liveStreamingDetails" in resource


def _comments_disabled(exc: httpx.HTTPStatusError) -> bool:
    """True for YouTube's 403 'this video has comments disabled' (e.g. livestreams).

    Other 403s — quotaExceeded, key restrictions — return False so they still raise.
    """
    if exc.response.status_code != 403:
        return False
    try:
        reasons = {e.get("reason") for e in exc.response.json()["error"]["errors"]}
    except (ValueError, LookupError, TypeError):
        return False
    return "commentsDisabled" in reasons


def _str_field(source: object, *path: str) -> str:
    """Dig a string out of nested dicts, returning "" if any step is missing."""
    current = source
    for key in path:
        if not isinstance(current, dict):
            return ""
        current = current.get(key)
    return current if isinstance(current, str) else ""


def _int_field(source: object, *path: str) -> int:
    """Dig a count out of nested dicts (the API returns them as strings); 0 if missing/non-numeric."""
    value = _str_field(source, *path)
    return int(value) if value.isdigit() else 0


class Video:
    """One upload's data stitched together — what ``Uploads[i]`` and iteration yield.

    ``view_count`` / ``like_count`` / ``duration`` come from the ``videos.list``
    resource; ``comments`` is populated only for IDs passed to ``add_comments``.
    """

    def __init__(
        self,
        *,
        video_id: str,
        title: str,
        description: str,
        published_at: str,
        view_count: int,
        like_count: int,
        duration: str,
        comments: list[dict[str, object]],
    ) -> None:
        self.video_id = video_id
        self.title = title
        self.description = description
        self.published_at = published_at
        self.view_count = view_count
        self.like_count = like_count
        self.duration = duration
        self.comments = comments

    def __repr__(self) -> str:
        return (
            f"Video(id={self.video_id!r}, title={self.title!r}, "
            f"views={self.view_count:,}, comments={len(self.comments)})"
        )


class Uploads:
    """A channel's uploads for one ``channel_id``, collected on construction.

    ``__init__`` calls ``get_uploads`` for the channel, then always pulls the
    fuller ``videos.list`` resource for every upload in one batched call. Comments
    are opt-in and selective: call ``add_comments`` with the video IDs you want,
    typically built from the ``selectors`` helpers.

    Indexing and iteration yield a ``Video`` per upload, stitching the
    playlistItem, its resource, and any fetched comments into one value.

    ``drop_livestreams`` (on by default) removes livestream and premiere entries
    after the resources come back; pass ``False`` to keep them. The unfiltered
    playlistItem list stays available as ``all_items``.

    Attributes:
        items: the ``playlistItem`` list, most recent first (livestreams removed
            unless ``drop_livestreams=False``).
        all_items: the unfiltered ``playlistItem`` list.
        resources: video ID -> ``videos.list`` resource (same filtering as ``items``).
        comments: video ID -> comment threads (only for IDs passed to ``add_comments``).
    """

    def __init__(
        self,
        channel_id: str,
        api_key: str,
        *,
        num_uploads: int = 100,
        drop_livestreams: bool = True,
        timeout: float = 10.0,
    ) -> None:
        playlist_items = get_uploads(
            api_key,
            channel_id=channel_id,
            num_videos=num_uploads,
            timeout=timeout,
            write_json=False,
        )
        self.all_items = playlist_items
        self.items = playlist_items
        self._api_key = api_key

        resources = get_videos(
            self.video_ids,
            api_key,
            parts=(*VIDEO_PARTS, "liveStreamingDetails"),
            auto_batching=True,
            timeout=timeout,
            write_json=False,
        )
        self.resources: dict[str, dict[str, object]] = {}
        for resource in resources:
            video_id = resource.get("id")
            if isinstance(video_id, str):
                self.resources[video_id] = resource

        if drop_livestreams:
            self._drop_livestreams()

        self.comments: dict[str, list[dict[str, object]]] = {}

    def _drop_livestreams(self) -> None:
        """Drop livestream/premiere entries from ``items`` and ``resources``.

        Reverse by constructing with ``drop_livestreams=False``.
        """
        live_ids = {vid for vid, res in self.resources.items() if _is_livestream(res)}
        self.items = [
            item
            for item in self.items
            if _str_field(item, "contentDetails", "videoId") not in live_ids
        ]
        for vid in live_ids:
            del self.resources[vid]

    @property
    def video_ids(self) -> list[str]:
        """Each upload's video ID, skipping any entry missing one."""
        ids = (_str_field(item, "contentDetails", "videoId") for item in self.items)
        return [vid for vid in ids if vid]

    @property
    def titles(self) -> list[str]:
        """Upload titles, dropping the blanks left by deleted/private videos."""
        titles = (_str_field(item, "snippet", "title") for item in self.items)
        return [title for title in titles if title]

    @property
    def descriptions(self) -> list[str]:
        """Upload descriptions, dropping empty ones."""
        texts = (_str_field(item, "snippet", "description") for item in self.items)
        return [text for text in texts if text]

    def add_comments(
        self,
        video_ids: Iterable[str],
        *,
        comments_per_video: int = 100,
        timeout: float = 10.0,
    ) -> None:
        """Fetch comment threads for the given video IDs and merge them into ``comments``.

        One request per video — ``commentThreads.list`` can't be batched. IDs
        already fetched are skipped, so repeated calls with different selections
        accumulate without re-spending quota. Videos with comments disabled
        (livestreams, etc.) are stored as ``[]``. Build ``video_ids`` with the
        ``selectors`` helpers, e.g. ``every_nth(first_n(u.video_ids, 20), 2)``.
        """
        for vid in video_ids:
            if vid in self.comments:
                continue
            try:
                self.comments[vid] = get_video_comments(
                    vid,
                    self._api_key,
                    num_comments=comments_per_video,
                    timeout=timeout,
                    write_json=False,
                )
            except httpx.HTTPStatusError as exc:
                if not _comments_disabled(exc):
                    raise
                print(f"comments disabled for {vid}, skipping")
                self.comments[vid] = []

    def to_dict(self) -> dict[str, object]:
        """The full collection: raw items, the videos.list resources, and any comments."""
        return {"items": self.items, "resources": self.resources, "comments": self.comments}

    def _view(self, item: dict[str, object]) -> Video:
        """Stitch one playlistItem together with its resource and comments."""
        vid = _str_field(item, "contentDetails", "videoId")
        resource = self.resources.get(vid, {})
        return Video(
            video_id=vid,
            title=_str_field(item, "snippet", "title"),
            description=_str_field(item, "snippet", "description"),
            published_at=_str_field(item, "contentDetails", "videoPublishedAt"),
            view_count=_int_field(resource, "statistics", "viewCount"),
            like_count=_int_field(resource, "statistics", "likeCount"),
            duration=_str_field(resource, "contentDetails", "duration"),
            comments=self.comments.get(vid, []),
        )

    def __getitem__(self, index: int) -> Video:
        return self._view(self.items[index])

    def __iter__(self) -> Iterator[Video]:
        return (self._view(item) for item in self.items)

    def __len__(self) -> int:
        return len(self.items)

    def __repr__(self) -> str:
        return (
            f"Uploads(items={len(self.items)}, "
            f"resources={len(self.resources)}, comments={len(self.comments)})"
        )
