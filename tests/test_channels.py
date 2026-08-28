import pytest

from yt_api.fetch.channels import (
    COMMENT_PARTS,
    COMMENTS_MAX_RESULTS_PER_PAGE,
    MAX_IDS_PER_REQUEST,
    MAX_RESULTS_PER_PAGE,
    UPLOADS_PARTS,
    get_channel_comments,
    get_channels,
    get_uploads,
)


def test_raises_when_neither_channel_ids_nor_handles_given():
    with pytest.raises(ValueError):
        get_channels("fake-api-key", write_json=False)


def test_raises_when_both_channel_ids_and_handles_given():
    with pytest.raises(ValueError):
        get_channels("fake-api-key", channel_ids=["a"], handles=["@b"], write_json=False)


def test_raises_when_ids_exceed_max_without_auto_batching():
    ids = [str(i) for i in range(MAX_IDS_PER_REQUEST + 1)]

    with pytest.raises(ValueError):
        get_channels("fake-api-key", channel_ids=ids, write_json=False)


def test_single_request_for_channel_ids_under_max(monkeypatch: pytest.MonkeyPatch):
    calls: list[list[str]] = []

    def fake_request(client, ids, part_value, api_key, hl):
        calls.append(ids)
        return [{"id": i} for i in ids]

    monkeypatch.setattr("yt_api.fetch.channels._request_channels_by_id", fake_request)

    ids = ["a", "b"]
    results = get_channels("fake-api-key", channel_ids=ids, write_json=False)

    assert calls == [ids]
    assert len(results) == 2


def test_auto_batching_splits_channel_ids_into_chunks(monkeypatch: pytest.MonkeyPatch):
    calls: list[list[str]] = []

    def fake_request(client, ids, part_value, api_key, hl):
        calls.append(ids)
        return [{"id": i} for i in ids]

    monkeypatch.setattr("yt_api.fetch.channels._request_channels_by_id", fake_request)

    ids = [str(i) for i in range(MAX_IDS_PER_REQUEST + 5)]
    results = get_channels("fake-api-key", channel_ids=ids, auto_batching=True, write_json=False)

    assert len(calls) == 2
    assert len(calls[0]) == MAX_IDS_PER_REQUEST
    assert len(calls[1]) == 5
    assert len(results) == len(ids)


def test_handles_are_looked_up_one_at_a_time(monkeypatch: pytest.MonkeyPatch):
    calls: list[str] = []

    def fake_request(client, handle, part_value, api_key, hl):
        calls.append(handle)
        return [{"id": handle}]

    monkeypatch.setattr("yt_api.fetch.channels._request_channel_by_handle", fake_request)

    handles = ["@one", "@two", "@three"]
    results = get_channels("fake-api-key", handles=handles, write_json=False)

    assert calls == handles
    assert len(results) == 3


def _channel(channel_id: str, uploads: str | None) -> dict[str, object]:
    related = {"uploads": uploads} if uploads is not None else {}
    return {"id": channel_id, "contentDetails": {"relatedPlaylists": related}}


def test_uploads_constants():
    assert UPLOADS_PARTS == ("snippet", "contentDetails")
    assert MAX_RESULTS_PER_PAGE == 50


def test_get_uploads_raises_when_neither_channel_id_nor_handle():
    with pytest.raises(ValueError):
        get_uploads("fake-api-key", write_json=False)


def test_get_uploads_raises_when_both_channel_id_and_handle():
    with pytest.raises(ValueError):
        get_uploads("fake-api-key", channel_id="CH1", handle="@x", write_json=False)


def test_get_uploads_returns_flat_list(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(
        "yt_api.fetch.channels.get_channels", lambda *a, **k: [_channel("CH1", "UU1")]
    )

    def fake_request(client, playlist_id, part_value, api_key, page_token, max_results):
        return [{"id": f"{playlist_id}-item"}], None

    monkeypatch.setattr("yt_api.fetch.channels._request_playlist_items", fake_request)

    result = get_uploads("fake-api-key", channel_id="CH1", write_json=False)

    assert result == [{"id": "UU1-item"}]


def test_get_uploads_pagination_respects_num_videos(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(
        "yt_api.fetch.channels.get_channels", lambda *a, **k: [_channel("CH1", "UU1")]
    )

    max_results_seen: list[int] = []

    def fake_request(client, playlist_id, part_value, api_key, page_token, max_results):
        max_results_seen.append(max_results)
        return [{"n": i} for i in range(max_results)], "next-token"

    monkeypatch.setattr("yt_api.fetch.channels._request_playlist_items", fake_request)

    result = get_uploads("fake-api-key", channel_id="CH1", num_videos=120, write_json=False)

    assert max_results_seen == [50, 50, 20]
    assert len(result) == 120


def test_get_uploads_stops_when_no_next_page_token(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(
        "yt_api.fetch.channels.get_channels", lambda *a, **k: [_channel("CH1", "UU1")]
    )

    calls: list[str | None] = []

    def fake_request(client, playlist_id, part_value, api_key, page_token, max_results):
        calls.append(page_token)
        return [{"n": 1}], None

    monkeypatch.setattr("yt_api.fetch.channels._request_playlist_items", fake_request)

    result = get_uploads("fake-api-key", channel_id="CH1", num_videos=500, write_json=False)

    assert calls == [None]
    assert len(result) == 1


def test_get_uploads_raises_when_channel_not_found(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr("yt_api.fetch.channels.get_channels", lambda *a, **k: [])

    with pytest.raises(ValueError):
        get_uploads("fake-api-key", channel_id="CH1", write_json=False)


def test_get_uploads_raises_when_channel_has_no_uploads_playlist(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(
        "yt_api.fetch.channels.get_channels", lambda *a, **k: [_channel("CH1", None)]
    )

    with pytest.raises(ValueError):
        get_uploads("fake-api-key", channel_id="CH1", write_json=False)


def test_comment_parts_is_snippet_only():
    """Only top-level comments are fetched — no `replies` part."""
    assert COMMENT_PARTS == ("snippet",)


def test_comments_max_results_per_page_is_100():
    assert COMMENTS_MAX_RESULTS_PER_PAGE == 100


def test_channel_comments_pages_until_num_comments_reached(monkeypatch: pytest.MonkeyPatch):
    max_results_seen: list[int] = []

    def fake_request(client, channel_id, part_value, api_key, page_token, max_results, hl, order):
        max_results_seen.append(max_results)
        return [{"id": i} for i in range(max_results)], "next-token"

    monkeypatch.setattr("yt_api.fetch.channels._request_comments_by_channel", fake_request)

    results = get_channel_comments("channel-id", "fake-api-key", num_comments=332, write_json=False)

    assert max_results_seen == [100, 100, 100, 32]
    assert len(results) == 332


def test_channel_comments_stops_when_pages_run_out(monkeypatch: pytest.MonkeyPatch):
    def fake_request(client, channel_id, part_value, api_key, page_token, max_results, hl, order):
        return [{"id": i} for i in range(8)], None

    monkeypatch.setattr("yt_api.fetch.channels._request_comments_by_channel", fake_request)

    results = get_channel_comments("channel-id", "fake-api-key", num_comments=100, write_json=False)

    assert len(results) == 8


def test_channel_comments_forwards_page_token(monkeypatch: pytest.MonkeyPatch):
    tokens_seen: list[str | None] = []

    def fake_request(client, channel_id, part_value, api_key, page_token, max_results, hl, order):
        tokens_seen.append(page_token)
        if page_token is None:
            return [{"id": i} for i in range(100)], "token-1"
        return [{"id": i} for i in range(50)], None

    monkeypatch.setattr("yt_api.fetch.channels._request_comments_by_channel", fake_request)

    results = get_channel_comments("channel-id", "fake-api-key", num_comments=200, write_json=False)

    assert tokens_seen == [None, "token-1"]
    assert len(results) == 150


def test_channel_comments_defaults_order_to_relevance_and_forwards_it(monkeypatch: pytest.MonkeyPatch):
    orders_seen: list[str] = []

    def fake_request(client, channel_id, part_value, api_key, page_token, max_results, hl, order):
        orders_seen.append(order)
        return [{"id": 1}], None

    monkeypatch.setattr("yt_api.fetch.channels._request_comments_by_channel", fake_request)

    get_channel_comments("channel-id", "fake-api-key", write_json=False)
    get_channel_comments("channel-id", "fake-api-key", order="time", write_json=False)

    assert orders_seen == ["relevance", "time"]


def test_channel_comments_rejects_unknown_order():
    with pytest.raises(ValueError):
        get_channel_comments("channel-id", "fake-api-key", order="best", write_json=False)
