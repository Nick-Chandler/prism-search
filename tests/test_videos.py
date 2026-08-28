import pytest

from yt_api.fetch.videos import MAX_IDS_PER_REQUEST, get_videos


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
