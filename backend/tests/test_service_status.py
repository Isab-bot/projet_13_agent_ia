"""Tests de l'état des services (étape 7), sans appeler les vrais services."""

import httpx
import pytest
from fastapi.testclient import TestClient

import app.main
from app.schemas import ServicesStatus, ServiceStatus
from app.services import service_status


def fail() -> bool:
    raise ConnectionError("panne")


def states(status: ServicesStatus) -> dict[str, str]:
    return {service.name: service.state for service in status.services}


def test_one_failure_does_not_hide_the_others(monkeypatch) -> None:
    monkeypatch.setattr(service_status, "YOUTUBE_API_KEY", "cle-de-test")
    result = service_status.get_services_status(
        {"lichess": lambda: True, "llm": fail, "rag": lambda: False}
    )
    assert states(result) == {
        "lichess": "up",
        "llm": "down",  # erreur levée
        "rag": "down",  # répond, mais la collection est absente
        "youtube": "unknown",  # clé présente : non testé, pour garder le quota
    }


def test_youtube_without_key_is_down(monkeypatch) -> None:
    monkeypatch.setattr(service_status, "YOUTUBE_API_KEY", "")
    result = service_status.get_services_status({"lichess": lambda: True})
    assert states(result)["youtube"] == "down"


@pytest.mark.parametrize(
    ("models", "expected"),
    [([service_status.OLLAMA_MODEL], True), (["autre-modele"], False)],
)
def test_llm_needs_the_right_model(monkeypatch, models, expected) -> None:
    def fake_get(url: str, timeout: float) -> httpx.Response:
        return httpx.Response(
            200,
            json={"models": [{"name": name} for name in models]},
            request=httpx.Request("GET", url),
        )

    monkeypatch.setattr(service_status.httpx, "get", fake_get)
    assert service_status.check_llm() is expected


def test_route_returns_200_even_with_a_failure(monkeypatch) -> None:
    fake = ServicesStatus(services=[ServiceStatus(name="llm", state="down")])
    monkeypatch.setattr(app.main, "get_services_status", lambda: fake)

    response = TestClient(app.main.app).get("/api/v1/status")

    assert response.status_code == 200
    assert response.json() == {"services": [{"name": "llm", "state": "down"}]}
