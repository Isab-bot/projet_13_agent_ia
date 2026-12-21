"""Tests de la route GET /api/v1/agent/{fen} (étape 5), avec un faux agent."""

import pytest
from fastapi.testclient import TestClient

import app.main

START_FEN = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"


class FakeAgent:
    """Faux graphe : renvoie un état final sans appeler aucun service."""

    def __init__(self, state: dict):
        self.state = state

    def invoke(self, state: dict) -> dict:
        return {"fen": state["fen"], **self.state}


@pytest.fixture
def client() -> TestClient:
    return TestClient(app.main.app)


def test_route_returns_answer_and_structured_data(client, monkeypatch) -> None:
    fake = FakeAgent(
        {"opening": None, "moves": [], "videos": [], "answer": "Texte", "unavailable": []}
    )
    monkeypatch.setattr(app.main, "agent", fake)

    response = client.get(f"/api/v1/agent/{START_FEN}")

    assert response.status_code == 200
    body = response.json()
    assert body["fen"] == START_FEN
    assert body["documents"] == []  # champ absent de l'état : liste vide
    assert body["answer"] == "Texte"


def test_route_partial_when_llm_down(client, monkeypatch) -> None:
    fake = FakeAgent(
        {"opening": None, "moves": [], "videos": [], "answer": None, "unavailable": ["llm"]}
    )
    monkeypatch.setattr(app.main, "agent", fake)

    response = client.get(f"/api/v1/agent/{START_FEN}")

    assert response.status_code == 200  # 200 partiel
    assert response.json()["answer"] is None
    assert response.json()["unavailable"] == ["llm"]


def test_route_invalid_fen_returns_422(client) -> None:
    response = client.get("/api/v1/agent/8/8/8/8/8/8/8/8 w - - 0 1")
    assert response.status_code == 422
    