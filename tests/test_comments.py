import pytest

from yt_api.fetch.comments import (
    MAX_RESULTS_PER_PAGE,
    PARTS,
    get_channel_comments,
    get_video_comments,
)


def test_parts_is_snippet_only():
    """Only top-level comments are fetched — no `replies` part."""
    assert PARTS == ("snippet",)


def test_max_results_per_page_is_100():
    assert MAX_RESULTS_PER_PAGE == 100


def test_channel_comments_pages_until_num_comments_reached(monkeypatch: pytest.MonkeyPatch):
    max_results_seen: list[int] = []

    def fake_request(client, channel_id, part_value, api_key, page_token, max_results, hl, order):
        max_results_seen.append(max_results)
        return [{"id": i} for i in range(max_results)], "next-token"

    monkeypatch.setattr("yt_api.fetch.comments._request_comments_by_channel", fake_request)

    results = get_channel_comments("channel-id", "fake-api-key", num_comments=332, write_json=False)

    assert max_results_seen == [100, 100, 100, 32]
    assert len(results) == 332


def test_channel_comments_stops_when_pages_run_out(monkeypatch: pytest.MonkeyPatch):
    def fake_request(client, channel_id, part_value, api_key, page_token, max_results, hl, order):
        return [{"id": i} for i in range(8)], None

    monkeypatch.setattr("yt_api.fetch.comments._request_comments_by_channel", fake_request)

    results = get_channel_comments("channel-id", "fake-api-key", num_comments=100, write_json=False)

    assert len(results) == 8


def test_channel_comments_forwards_page_token(monkeypatch: pytest.MonkeyPatch):
    tokens_seen: list[str | None] = []

    def fake_request(client, channel_id, part_value, api_key, page_token, max_results, hl, order):
        tokens_seen.append(page_token)
        if page_token is None:
            return [{"id": i} for i in range(100)], "token-1"
        return [{"id": i} for i in range(50)], None

    monkeypatch.setattr("yt_api.fetch.comments._request_comments_by_channel", fake_request)

    results = get_channel_comments("channel-id", "fake-api-key", num_comments=200, write_json=False)

    assert tokens_seen == [None, "token-1"]
    assert len(results) == 150


def test_channel_comments_defaults_order_to_relevance_and_forwards_it(monkeypatch: pytest.MonkeyPatch):
    orders_seen: list[str] = []

    def fake_request(client, channel_id, part_value, api_key, page_token, max_results, hl, order):
        orders_seen.append(order)
        return [{"id": 1}], None

    monkeypatch.setattr("yt_api.fetch.comments._request_comments_by_channel", fake_request)

    get_channel_comments("channel-id", "fake-api-key", write_json=False)
    get_channel_comments("channel-id", "fake-api-key", order="time", write_json=False)

    assert orders_seen == ["relevance", "time"]


def test_channel_comments_rejects_unknown_order():
    with pytest.raises(ValueError):
        get_channel_comments("channel-id", "fake-api-key", order="best", write_json=False)


def test_video_comments_pages_until_num_comments_reached(monkeypatch: pytest.MonkeyPatch):
    max_results_seen: list[int] = []

    def fake_request(client, video_id, part_value, api_key, page_token, max_results, hl):
        max_results_seen.append(max_results)
        return [{"id": i} for i in range(max_results)], "next-token"

    monkeypatch.setattr("yt_api.fetch.comments._request_comments_by_video", fake_request)

    results = get_video_comments("video-id", "fake-api-key", num_comments=150, write_json=False)

    assert max_results_seen == [100, 50]
    assert len(results) == 150


def test_video_comments_stops_when_pages_run_out(monkeypatch: pytest.MonkeyPatch):
    def fake_request(client, video_id, part_value, api_key, page_token, max_results, hl):
        return [{"id": i} for i in range(3)], None

    monkeypatch.setattr("yt_api.fetch.comments._request_comments_by_video", fake_request)

    results = get_video_comments("video-id", "fake-api-key", num_comments=100, write_json=False)

    assert len(results) == 3
