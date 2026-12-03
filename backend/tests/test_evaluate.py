"""Tests de la route GET /api/v1/evaluate/{fen} (sous-étape 2.6), sans lancer Stockfish.

monkeypatch remplace l'analyste Stockfish par un faux collègue pendant le test.
"""

import pytest
from fastapi.testclient import TestClient

import app.main
from app.schemas import EngineAnalysis
from app.services.stockfish import StockfishUnavailableError

START_FEN = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"


@pytest.fixture
def client() -> TestClient:
    return TestClient(app.main.app)


def test_valid_fen_returns_200_and_full_fen(client, monkeypatch) -> None:
    def fake_stockfish(board):
        return EngineAnalysis(fen=board.fen(), depth=15, moves=[])

    monkeypatch.setattr(app.main, "analyse_position", fake_stockfish)

    response = client.get(f"/api/v1/evaluate/{START_FEN}")

    assert response.status_code == 200
    assert response.json()["fen"] == START_FEN  # FEN arrivée entière


def test_invalid_fen_returns_422_without_calling_stockfish(client, monkeypatch) -> None:
    calls = []
    monkeypatch.setattr(app.main, "analyse_position", lambda board: calls.append(board))

    response = client.get("/api/v1/evaluate/8/8/8/8/8/8/8/8 w - - 0 1")

    assert response.status_code == 422
    assert calls == []  # l'analyste n'a pas été appelé


def test_stockfish_down_returns_503(client, monkeypatch) -> None:
    def stockfish_down(board):
        raise StockfishUnavailableError("Stockfish est introuvable")

    monkeypatch.setattr(app.main, "analyse_position", stockfish_down)

    response = client.get(f"/api/v1/evaluate/{START_FEN}")

    assert response.status_code == 503