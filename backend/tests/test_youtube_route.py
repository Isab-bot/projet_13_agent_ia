"""Tests des routes GET /api/v1/videos/{opening} et GET /api/v1/videos (4.4 et 4.4 bis).

monkeypatch remplace le service YouTube par un acteur pendant le test (aucun quota).
"""

import pytest
from fastapi.testclient import TestClient

import app.main
from app.schemas import Video, VideoSearchResult
from app.services.youtube import YouTubeUnavailableError

VIDEO = Video(
    video_id="2miolLK8DiI",
    title="Sicilian Defense ALL Variations Explained in 15 Minutes",
    channel="Remote Chess Academy",
    url="https://www.youtube.com/watch?v=2miolLK8DiI",
    embed_url="https://www.youtube.com/embed/2miolLK8DiI",
    kind="opening",
)


@pytest.fixture
def client() -> TestClient:
    return TestClient(app.main.app)


@pytest.fixture
def calls(monkeypatch) -> list:
    """Remplace les deux fonctions du service par des acteurs qui notent chaque appel."""
    recorded = []

    def fake_search(opening):
        recorded.append(opening)
        return VideoSearchResult(
            opening=opening, query=f"{opening} ...", videos=[VIDEO]
        )

    def fake_general():
        recorded.append(None)
        general = VIDEO.model_copy(update={"kind": "general"})
        return VideoSearchResult(opening=None, query="general", videos=[general])

    monkeypatch.setattr(app.main, "search_videos", fake_search)
    monkeypatch.setattr(app.main, "general_videos", fake_general)
    return recorded


def test_opening_route_returns_200(client, calls) -> None:
    response = client.get("/api/v1/videos/Sicilian Defense")

    assert response.status_code == 200
    body = response.json()
    assert body["opening"] == "Sicilian Defense"
    assert body["videos"][0]["kind"] == "opening"
    assert calls == ["Sicilian Defense"]


def test_apostrophe_in_opening_name_is_accepted(client, calls) -> None:
    response = client.get("/api/v1/videos/Queen's Gambit")

    assert response.status_code == 200
    assert calls == ["Queen's Gambit"]


@pytest.mark.parametrize("opening", ["a", "x" * 101])
def test_bad_length_returns_422_without_calling_service(client, calls, opening) -> None:
    response = client.get(f"/api/v1/videos/{opening}")

    assert response.status_code == 422
    assert calls == []  # refusé au guichet : aucun quota consommé


def test_general_route_returns_200(client, calls) -> None:
    response = client.get("/api/v1/videos")

    assert response.status_code == 200
    body = response.json()
    assert body["opening"] is None
    assert body["videos"][0]["kind"] == "general"
    assert calls == [None]


@pytest.mark.parametrize("path", ["/api/v1/videos/Sicilian Defense", "/api/v1/videos"])
def test_youtube_unavailable_returns_503(client, monkeypatch, path) -> None:
    def unavailable(*args, **kwargs):
        raise YouTubeUnavailableError("YouTube a répondu avec le statut 403")

    monkeypatch.setattr(app.main, "search_videos", unavailable)
    monkeypatch.setattr(app.main, "general_videos", unavailable)

    response = client.get(path)

    assert response.status_code == 503
    assert response.json() == {"detail": "YouTube a répondu avec le statut 403"}