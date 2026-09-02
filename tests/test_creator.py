import pytest

from yt_api.creator.Creator import Creator


def _channel(channel_id: str) -> dict[str, object]:
    return {
        "id": channel_id,
        "snippet": {
            "title": f"{channel_id} title",
            "description": f"{channel_id} description",
            "publishedAt": "2015-03-14T09:26:53Z",
            "thumbnails": {"default": {"url": f"https://yt3.example/{channel_id}/88.jpg"}},
        },
        "statistics": {
            "subscriberCount": "1230000",
            "viewCount": "456789",
            "videoCount": "42",
        },
    }


def _patch_all(
    monkeypatch: pytest.MonkeyPatch,
    *,
    channels: list[dict[str, object]] | None = None,
    upload_titles: list[str] | None = None,
) -> tuple[list[dict[str, object]], list[dict[str, object]]]:
    """Patch the three composed fetchers. Returns the (uploads, comments) call logs."""
    if channels is None:
        channels = [_channel("CH1")]

    upload_calls: list[dict[str, object]] = []
    comment_calls: list[dict[str, object]] = []

    monkeypatch.setattr("yt_api.creator.Creator.get_channels", lambda *a, **k: channels)

    def fake_uploads(api_key, *, channel_id=None, num_videos=100, **kwargs):
        upload_calls.append({"channel_id": channel_id, "num_videos": num_videos})
        if upload_titles is not None:
            return [{"snippet": {"title": t}} for t in upload_titles]
        return [{"snippet": {"title": f"video {i}"}} for i in range(num_videos)]

    def fake_comments(channel_id, api_key, *, num_comments=100, order="relevance", **kwargs):
        comment_calls.append(
            {"channel_id": channel_id, "num_comments": num_comments, "order": order}
        )
        return [{"n": i} for i in range(num_comments)]

    monkeypatch.setattr("yt_api.creator.Creator.get_channel_comments", fake_comments)
    # Creator builds an Uploads object, which calls get_uploads itself and then
    # fetches the videos.list resources on construction — stub both.
    monkeypatch.setattr(
        "yt_api.creator.components.Uploads.Uploads.get_uploads", fake_uploads
    )
    monkeypatch.setattr(
        "yt_api.creator.components.Uploads.Uploads.get_videos", lambda *a, **k: []
    )

    return upload_calls, comment_calls


def test_raises_when_neither_channel_id_nor_handle():
    with pytest.raises(ValueError):
        Creator("fake-api-key", write_json=False)


def test_raises_when_both_channel_id_and_handle():
    with pytest.raises(ValueError):
        Creator("fake-api-key", channel_id="CH1", handle="@x", write_json=False)


def test_raises_when_comments_rel_is_non_zero():
    # relevance ordering 400s on the channel-wide filter — see TODO.md
    with pytest.raises(ValueError):
        Creator("fake-api-key", channel_id="CH1", comments_rel=10, write_json=False)


def test_comments_rel_guard_runs_before_any_fetching(monkeypatch: pytest.MonkeyPatch):
    _, comment_calls = _patch_all(monkeypatch)

    with pytest.raises(ValueError):
        Creator("fake-api-key", channel_id="CH1", comments_rel=10, write_json=False)

    assert comment_calls == []


def test_raises_when_channel_not_found(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr("yt_api.creator.Creator.get_channels", lambda *a, **k: [])

    with pytest.raises(ValueError):
        Creator("fake-api-key", channel_id="CH1", write_json=False)


def test_handle_resolves_to_id_for_downstream_calls(monkeypatch: pytest.MonkeyPatch):
    upload_calls, comment_calls = _patch_all(monkeypatch)

    creator = Creator("fake-api-key", handle="@one", write_json=False)

    assert creator.id == "CH1"
    assert upload_calls[0]["channel_id"] == "CH1"
    assert comment_calls[0]["channel_id"] == "CH1"


def test_defaults_make_one_recency_comment_call(monkeypatch: pytest.MonkeyPatch):
    _, comment_calls = _patch_all(monkeypatch)

    creator = Creator("fake-api-key", channel_id="CH1", write_json=False)

    assert len(comment_calls) == 1
    assert comment_calls[0]["order"] == "time"
    assert comment_calls[0]["num_comments"] == 100
    assert creator.comments["relevance"] == []
    assert len(creator.comments["time"]) == 100


def test_zero_counts_skip_all_comment_calls(monkeypatch: pytest.MonkeyPatch):
    _, comment_calls = _patch_all(monkeypatch)

    creator = Creator("fake-api-key", channel_id="CH1", comments_rec=0, write_json=False)

    assert comment_calls == []
    assert creator.comments == {"relevance": [], "time": []}


def test_num_uploads_forwarded_as_num_videos(monkeypatch: pytest.MonkeyPatch):
    upload_calls, _ = _patch_all(monkeypatch)

    Creator("fake-api-key", channel_id="CH1", num_uploads=20, write_json=False)

    assert upload_calls[0]["num_videos"] == 20


def test_to_dict_shape(monkeypatch: pytest.MonkeyPatch):
    _patch_all(monkeypatch)

    creator = Creator("fake-api-key", channel_id="CH1", num_uploads=3, comments_rec=2, write_json=False)
    result = creator.to_dict()

    assert set(result) == {"channel", "uploads", "comments"}
    assert result["channel"] == _channel("CH1")
    assert result["uploads"] == creator.uploads.to_dict()
    assert result["comments"] == {"relevance": [], "time": [{"n": 0}, {"n": 1}]}


def test_accessors_read_channel_snippet(monkeypatch: pytest.MonkeyPatch):
    _patch_all(monkeypatch)

    creator = Creator("fake-api-key", channel_id="CH1", write_json=False)

    assert creator.title == "CH1 title"
    assert creator.description == "CH1 description"
    assert creator.thumbnail_url == "https://yt3.example/CH1/88.jpg"
    assert creator.created_date == "2015-03-14"


def test_accessors_read_channel_statistics(monkeypatch: pytest.MonkeyPatch):
    _patch_all(monkeypatch)

    creator = Creator("fake-api-key", channel_id="CH1", write_json=False)

    assert creator.subscriber_count == 1230000
    assert creator.view_count == 456789
    assert creator.video_count == 42


def test_counts_are_zero_when_statistics_missing(monkeypatch: pytest.MonkeyPatch):
    """A channel hiding its subscriber count omits the field entirely."""
    _patch_all(monkeypatch, channels=[{"id": "CH1", "statistics": {"viewCount": "7"}}])

    creator = Creator("fake-api-key", channel_id="CH1", write_json=False)

    assert creator.subscriber_count == 0
    assert creator.view_count == 7
    assert creator.video_count == 0


def test_accessors_return_empty_string_when_snippet_missing(monkeypatch: pytest.MonkeyPatch):
    _patch_all(monkeypatch, channels=[{"id": "CH1"}])

    creator = Creator("fake-api-key", channel_id="CH1", write_json=False)

    assert creator.title == ""
    assert creator.description == ""
    assert creator.thumbnail_url == ""
    assert creator.created_date == ""


def test_video_titles_skips_untitled_placeholder_entries(monkeypatch: pytest.MonkeyPatch):
    _patch_all(monkeypatch, upload_titles=["first", "", "third"])

    creator = Creator("fake-api-key", channel_id="CH1", write_json=False)

    assert creator.video_titles == ["first", "third"]


def test_video_titles_skips_entries_with_no_snippet(monkeypatch: pytest.MonkeyPatch):
    _patch_all(monkeypatch)
    monkeypatch.setattr(
        "yt_api.creator.components.Uploads.Uploads.get_uploads",
        lambda *a, **k: [{"snippet": {"title": "kept"}}, {"id": "no-snippet"}],
    )

    creator = Creator("fake-api-key", channel_id="CH1", write_json=False)

    assert creator.video_titles == ["kept"]


def test_repr(monkeypatch: pytest.MonkeyPatch):
    _patch_all(monkeypatch)

    creator = Creator("fake-api-key", channel_id="CH1", num_uploads=3, comments_rec=2, write_json=False)

    assert repr(creator) == "Creator(id='CH1', title='CH1 title', uploads=3, comments=2)"
