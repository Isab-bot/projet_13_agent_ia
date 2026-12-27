"""Tests du CORS (étape 7) : seule l'interface Angular peut lire les réponses."""

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)
ROUTE = "/api/v1/healthcheck"


def test_angular_origin_is_allowed() -> None:
    response = client.get(ROUTE, headers={"Origin": "http://localhost:4200"})
    assert response.headers["access-control-allow-origin"] == "http://localhost:4200"


def test_other_origin_is_not_allowed() -> None:
    response = client.get(ROUTE, headers={"Origin": "http://site-inconnu.example"})
    assert "access-control-allow-origin" not in response.headers
