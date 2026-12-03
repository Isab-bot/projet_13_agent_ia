"""Tests de la route GET /api/v1/analyze/{fen} (sous-étape 2.9), sans réseau ni moteur.

monkeypatch remplace le chef d'équipe par un faux collègue pendant le test.
"""

import pytest
from fastapi.testclient import TestClient

import app.main
from app.schemas import AggregatedAnalysis
from app.services.aggregator import AnalysisUnavailableError

START_FEN = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"


@pytest.fixture
def client() -> TestClient:
    return TestClient(app.main.app)


def test_valid_fen_returns_200_and_full_fen(client, monkeypatch) -> None:
    def fake_aggregate(board):
        return AggregatedAnalysis(
            fen=board.fen(), opening=None,
            lichess_available=True, stockfish_available=True, moves=[],
        )

    monkeypatch.setattr(app.main, "aggregate", fake_aggregate)

    response = client.get(f"/api/v1/analyze/{START_FEN}")

    assert response.status_code == 200
    assert response.json()["fen"] == START_FEN


def test_invalid_fen_returns_422_without_calling_aggregate(client, monkeypatch) -> None:
    calls = []
    monkeypatch.setattr(app.main, "aggregate", lambda board: calls.append(board))

    response = client.get("/api/v1/analyze/8/8/8/8/8/8/8/8 w - - 0 1")

    assert response.status_code == 422
    assert calls == []  # le chef d'équipe n'a pas été appelé


def test_both_services_down_returns_503(client, monkeypatch) -> None:
    def both_down(board):
        raise AnalysisUnavailableError("Lichess et Stockfish sont indisponibles")

    monkeypatch.setattr(app.main, "aggregate", both_down)

    response = client.get(f"/api/v1/analyze/{START_FEN}")

    assert response.status_code == 503
    assert "indisponibles" in response.json()["detail"]