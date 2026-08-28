import pytest

from yt_api.creator.deprecated.creator import get_creator

# get_creator is deprecated on purpose; test_warns_deprecated covers the warning itself.
pytestmark = pytest.mark.filterwarnings("ignore::DeprecationWarning")


def _channel(channel_id: str) -> dict[str, object]:
    return {"id": channel_id, "snippet": {"title": channel_id}}


def _patch_all(
    monkeypatch: pytest.MonkeyPatch,
    *,
    channels: list[dict[str, object]] | None = None,
) -> tuple[list[dict[str, object]], list[dict[str, object]]]:
    """Patch the three composed fetchers. Returns the (uploads, comments) call logs."""
    if channels is None:
        channels = [_channel("CH1")]

    upload_calls: list[dict[str, object]] = []
    comment_calls: list[dict[str, object]] = []

    monkeypatch.setattr("yt_api.creator.deprecated.creator.get_channels", lambda *a, **k: channels)

    def fake_uploads(api_key, *, channel_id=None, num_videos=100, **kwargs):
        upload_calls.append({"channel_id": channel_id, "num_videos": num_videos})
        return [{"n": i} for i in range(num_videos)]

    def fake_comments(channel_id, api_key, *, num_comments=100, order="relevance", **kwargs):
        comment_calls.append(
            {"channel_id": channel_id, "num_comments": num_comments, "order": order}
        )
        return [{"n": i} for i in range(num_comments)]

    monkeypatch.setattr("yt_api.creator.deprecated.creator.get_uploads", fake_uploads)
    monkeypatch.setattr("yt_api.creator.deprecated.creator.get_channel_comments", fake_comments)

    return upload_calls, comment_calls


def test_raises_when_neither_channel_id_nor_handle():
    with pytest.raises(ValueError):
        get_creator("fake-api-key", write_json=False)


def test_raises_when_both_channel_id_and_handle():
    with pytest.raises(ValueError):
        get_creator("fake-api-key", channel_id="CH1", handle="@x", write_json=False)


def test_raises_when_comments_rel_is_non_zero():
    # relevance ordering 400s on the channel-wide filter — see TODO.md
    with pytest.raises(ValueError):
        get_creator("fake-api-key", channel_id="CH1", comments_rel=10, write_json=False)


def test_comments_rel_guard_runs_before_any_fetching(monkeypatch: pytest.MonkeyPatch):
    _, comment_calls = _patch_all(monkeypatch)

    with pytest.raises(ValueError):
        get_creator("fake-api-key", channel_id="CH1", comments_rel=10, write_json=False)

    assert comment_calls == []


def test_raises_when_channel_not_found(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr("yt_api.creator.deprecated.creator.get_channels", lambda *a, **k: [])

    with pytest.raises(ValueError):
        get_creator("fake-api-key", channel_id="CH1", write_json=False)


def test_handle_resolves_to_id_for_downstream_calls(monkeypatch: pytest.MonkeyPatch):
    upload_calls, comment_calls = _patch_all(monkeypatch)

    get_creator("fake-api-key", handle="@one", write_json=False)

    assert upload_calls[0]["channel_id"] == "CH1"
    assert comment_calls[0]["channel_id"] == "CH1"


def test_defaults_make_one_recency_comment_call(monkeypatch: pytest.MonkeyPatch):
    _, comment_calls = _patch_all(monkeypatch)

    result = get_creator("fake-api-key", channel_id="CH1", write_json=False)

    assert len(comment_calls) == 1
    assert comment_calls[0]["order"] == "time"
    assert comment_calls[0]["num_comments"] == 100
    assert result["comments"] == {"relevance": [], "time": [{"n": i} for i in range(100)]}


def test_comments_rec_count_is_forwarded(monkeypatch: pytest.MonkeyPatch):
    _, comment_calls = _patch_all(monkeypatch)

    get_creator("fake-api-key", channel_id="CH1", comments_rec=25, write_json=False)

    assert [call["order"] for call in comment_calls] == ["time"]
    assert [call["num_comments"] for call in comment_calls] == [25]


def test_zero_counts_skip_all_comment_calls(monkeypatch: pytest.MonkeyPatch):
    _, comment_calls = _patch_all(monkeypatch)

    result = get_creator("fake-api-key", channel_id="CH1", comments_rec=0, write_json=False)

    assert comment_calls == []
    assert result["comments"] == {"relevance": [], "time": []}


def test_num_uploads_forwarded_as_num_videos(monkeypatch: pytest.MonkeyPatch):
    upload_calls, _ = _patch_all(monkeypatch)

    get_creator("fake-api-key", channel_id="CH1", num_uploads=20, write_json=False)

    assert upload_calls[0]["num_videos"] == 20


def test_output_shape(monkeypatch: pytest.MonkeyPatch):
    _patch_all(monkeypatch)

    result = get_creator(
        "fake-api-key", channel_id="CH1", num_uploads=3, comments_rec=2, write_json=False
    )

    assert set(result) == {"channel", "uploads", "comments"}
    assert result["channel"] == _channel("CH1")
    assert result["uploads"] == [{"n": 0}, {"n": 1}, {"n": 2}]
    assert result["comments"] == {"relevance": [], "time": [{"n": 0}, {"n": 1}]}


def test_warns_deprecated(monkeypatch: pytest.MonkeyPatch) -> None:
    _patch_all(monkeypatch)
    with pytest.warns(DeprecationWarning, match="get_creator is deprecated"):
        get_creator("fake-api-key", channel_id="CH1", write_json=False)
