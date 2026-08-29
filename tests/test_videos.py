import pytest

from yt_api.fetch.videos import (
    COMMENT_PARTS,
    COMMENTS_MAX_RESULTS_PER_PAGE,
    MAX_IDS_PER_REQUEST,
    ORDERS,
    get_video_comments,
    get_videos,
)


def test_raises_when_ids_exceed_max_without_auto_batching():
    ids = [str(i) for i in range(MAX_IDS_PER_REQUEST + 1)]

    with pytest.raises(ValueError):
        get_videos(ids, "fake-api-key", write_json=False)


def test_single_request_when_under_max(monkeypatch: pytest.MonkeyPatch):
    calls: list[list[str]] = []

    def fake_request_videos(client, ids, part_value, api_key, hl):
        calls.append(ids)
        return [{"id": i} for i in ids]

    monkeypatch.setattr("yt_api.fetch.videos._request_videos", fake_request_videos)

    ids = ["a", "b", "c"]
    results = get_videos(ids, "fake-api-key", write_json=False)

    assert calls == [ids]
    assert len(results) == 3


def test_auto_batching_splits_ids_into_chunks(monkeypatch: pytest.MonkeyPatch):
    calls: list[list[str]] = []

    def fake_request_videos(client, ids, part_value, api_key, hl):
        calls.append(ids)
        return [{"id": i} for i in ids]

    monkeypatch.setattr("yt_api.fetch.videos._request_videos", fake_request_videos)

    ids = [str(i) for i in range(MAX_IDS_PER_REQUEST + 10)]
    results = get_videos(ids, "fake-api-key", auto_batching=True, write_json=False)

    assert len(calls) == 2
    assert len(calls[0]) == MAX_IDS_PER_REQUEST
    assert len(calls[1]) == 10
    assert len(results) == len(ids)


def test_comment_parts_is_snippet_only():
    """Only top-level comments are fetched — no `replies` part."""
    assert COMMENT_PARTS == ("snippet",)


def test_comments_max_results_per_page_is_100():
    assert COMMENTS_MAX_RESULTS_PER_PAGE == 100


def test_video_comments_pages_until_num_comments_reached(monkeypatch: pytest.MonkeyPatch):
    max_results_seen: list[int] = []

    def fake_request(client, video_id, part_value, api_key, page_token, max_results, hl, order):
        max_results_seen.append(max_results)
        return [{"id": i} for i in range(max_results)], "next-token"

    monkeypatch.setattr("yt_api.fetch.videos._request_comments_by_video", fake_request)

    results = get_video_comments("video-id", "fake-api-key", num_comments=150, write_json=False)

    assert max_results_seen == [100, 50]
    assert len(results) == 150


def test_video_comments_stops_when_pages_run_out(monkeypatch: pytest.MonkeyPatch):
    def fake_request(client, video_id, part_value, api_key, page_token, max_results, hl, order):
        return [{"id": i} for i in range(3)], None

    monkeypatch.setattr("yt_api.fetch.videos._request_comments_by_video", fake_request)

    results = get_video_comments("video-id", "fake-api-key", num_comments=100, write_json=False)

    assert len(results) == 3


def test_video_comments_defaults_to_relevance_order(monkeypatch: pytest.MonkeyPatch):
    order_seen: list[str] = []

    def fake_request(client, video_id, part_value, api_key, page_token, max_results, hl, order):
        order_seen.append(order)
        return [{"id": i} for i in range(3)], None

    monkeypatch.setattr("yt_api.fetch.videos._request_comments_by_video", fake_request)

    get_video_comments("video-id", "fake-api-key", write_json=False)
    get_video_comments("video-id", "fake-api-key", order="time", write_json=False)

    assert order_seen == ["relevance", "time"]


def test_video_comments_raises_on_unknown_order():
    with pytest.raises(ValueError):
        get_video_comments("video-id", "fake-api-key", order="best", write_json=False)


def test_orders_are_relevance_and_time():
    assert ORDERS == ("relevance", "time")
