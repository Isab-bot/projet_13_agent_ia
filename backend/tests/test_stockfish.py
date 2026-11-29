"""Tests du service Stockfish (sous-étape 2.5), sans lancer le vrai moteur.

FakeEngine joue le rôle de Stockfish : chaque test lui donne ses réponses.
"""

import chess
import chess.engine
import pytest

from app.services import stockfish
from app.services.stockfish import StockfishUnavailableError, analyse_position


class FakeEngine:
    """Acteur qui remplace Stockfish et note ce qu'on lui demande."""

    def __init__(self, infos: list[dict]) -> None:
        self.infos = infos
        self.calls = []

    def analyse(self, board, limit, multipv, root_moves):
        self.calls.append({"multipv": multipv, "root_moves": root_moves})
        return self.infos


def line(score, *ucis: str) -> dict:
    """Une ligne d'analyse comme chess.engine la renvoie (point de vue des blancs)."""
    return {
        "score": chess.engine.PovScore(score, chess.WHITE),
        "pv": [chess.Move.from_uci(uci) for uci in ucis],
    }


def test_best_moves_are_structured() -> None:
    engine = FakeEngine([
        line(chess.engine.Cp(32), "e2e4", "c7c5", "b1c3"),
        line(chess.engine.Cp(25), "d2d4", "g8f6"),
    ])

    result = analyse_position(chess.Board(), engine=engine)

    assert [move.san for move in result.moves] == ["e4", "d4"]
    assert result.moves[0].score_cp == 32
    assert result.moves[0].mate is None
    assert result.moves[0].pv == ["e4", "c5", "Nc3"]
    assert engine.calls[0]["multipv"] == stockfish.STOCKFISH_MULTIPV


def test_mate_is_reported() -> None:
    # Mat du berger possible : Dxf7#
    board = chess.Board("r1bqkbnr/pppp1ppp/2n5/4p3/2B1P3/5Q2/PPPP1PPP/RNB1K1NR w KQkq - 4 4")
    engine = FakeEngine([line(chess.engine.Mate(1), "f3f7")])

    result = analyse_position(board, engine=engine)

    assert result.moves[0].san == "Qxf7#"
    assert result.moves[0].mate == 1
    assert result.moves[0].score_cp is None


def test_given_moves_are_evaluated() -> None:
    moves = [chess.Move.from_uci("e2e4"), chess.Move.from_uci("d2d3")]
    engine = FakeEngine([
        line(chess.engine.Cp(32), "e2e4"),
        line(chess.engine.Cp(-5), "d2d3"),
    ])

    result = analyse_position(chess.Board(), moves=moves, engine=engine)

    assert engine.calls[0]["root_moves"] == moves  # seulement ces coups
    assert engine.calls[0]["multipv"] == 2  # un résultat par coup donné
    assert [move.score_cp for move in result.moves] == [32, -5]


def test_missing_program_raises_stockfish_unavailable(monkeypatch) -> None:
    monkeypatch.setattr(stockfish, "STOCKFISH_PATH", "programme_qui_n_existe_pas")

    with pytest.raises(StockfishUnavailableError, match="introuvable"):
        analyse_position(chess.Board())


def test_game_over_returns_no_moves() -> None:
    mated = chess.Board("rnb1kbnr/pppp1ppp/8/4p3/6Pq/5P2/PPPPP2P/RNBQKBNR w KQkq - 1 3")

    result = analyse_position(mated, engine=FakeEngine([]))

    assert result.moves == []