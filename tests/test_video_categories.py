import httpx
import pytest

from yt_api.fetch.video_categories import PARTS, get_video_categories


class FakeResponse:
    def __init__(self, payload: dict[str, object]):
        self._payload = payload

    def raise_for_status(self) -> None:
        pass

    def json(self) -> dict[str, object]:
        return self._payload


def test_parts_is_snippet_only():
    assert PARTS == ("snippet",)


def test_default_region_and_language(monkeypatch: pytest.MonkeyPatch):
    captured: dict[str, object] = {}

    def fake_get(self, url, params=None, **kwargs):
        captured["url"] = url
        captured["params"] = params
        return FakeResponse({"items": [{"id": "1"}, {"id": "2"}]})

    monkeypatch.setattr(httpx.Client, "get", fake_get)

    results = get_video_categories("fake-api-key", write_json=False)

    assert captured["url"] == "https://www.googleapis.com/youtube/v3/videoCategories"
    assert captured["params"]["regionCode"] == "US"
    assert captured["params"]["hl"] == "en"
    assert captured["params"]["part"] == "snippet"
    assert len(results) == 2


def test_custom_region_and_language_are_passed_through(monkeypatch: pytest.MonkeyPatch):
    captured: dict[str, object] = {}

    def fake_get(self, url, params=None, **kwargs):
        captured["params"] = params
        return FakeResponse({"items": []})

    monkeypatch.setattr(httpx.Client, "get", fake_get)

    get_video_categories("fake-api-key", region_code="GB", hl="fr", write_json=False)

    assert captured["params"]["regionCode"] == "GB"
    assert captured["params"]["hl"] == "fr"
