"""Tests du service d'agrégation (sous-étape 2.8), sans réseau ni moteur.

Le documentaliste et l'analyste sont remplacés par des faux collègues.
"""

import chess
import pytest

from app.schemas import (
    EngineAnalysis,
    EngineMove,
    TheoreticalMove,
    TheoreticalMovesResult,
)
from app.services.aggregator import AnalysisUnavailableError, aggregate
from app.services.lichess import LichessUnavailableError
from app.services.stockfish import StockfishUnavailableError

BOARD = chess.Board()


def theory_move(uci: str, san: str, games: int) -> TheoreticalMove:
    return TheoreticalMove(
        uci=uci, san=san, average_rating=2400, games=games,
        white_pct=32.0, draws_pct=45.0, black_pct=23.0, opening=None,
    )


def engine_move(uci: str, san: str, score: int) -> EngineMove:
    return EngineMove(uci=uci, san=san, score_cp=score, mate=None, pv=[san])


def fake_lichess(board):
    """Lichess propose e4, d4, c4 (+ un 4e coup qui doit être ignoré)."""
    return TheoreticalMovesResult(
        fen=board.fen(), games=100, white_pct=32.0, draws_pct=45.0, black_pct=23.0,
        opening=None,
        moves=[
            theory_move("e2e4", "e4", 1368125),
            theory_move("d2d4", "d4", 1070515),
            theory_move("c2c4", "c4", 206316),
            theory_move("g2g3", "g3", 20769),
        ],
    )


def fake_stockfish(board):
    """Stockfish propose Nf3, e4, d4 (Nf3 en premier pour tester l'ordre)."""
    return EngineAnalysis(
        fen=board.fen(), depth=18,
        moves=[
            engine_move("g1f3", "Nf3", 40),
            engine_move("e2e4", "e4", 35),
            engine_move("d2d4", "d4", 16),
        ],
    )


def lichess_down(board):
    raise LichessUnavailableError("Lichess ne répond pas")


def stockfish_down(board):
    raise StockfishUnavailableError("Stockfish est introuvable")


def test_moves_are_merged_deduplicated_and_ordered() -> None:
    result = aggregate(BOARD, lichess=fake_lichess, stockfish=fake_stockfish)

    # 4 lignes : les deux (ordre Stockfish), puis Lichess seul, puis Stockfish seul
    assert [move.san for move in result.moves] == ["e4", "d4", "c4", "Nf3"]
    assert result.moves[0].sources == ["lichess", "stockfish"]


def test_ranks_are_kept() -> None:
    result = aggregate(BOARD, lichess=fake_lichess, stockfish=fake_stockfish)
    ranks = {move.san: (move.lichess_rank, move.stockfish_rank) for move in result.moves}

    assert ranks == {"e4": (1, 2), "d4": (2, 3), "c4": (3, None), "Nf3": (None, 1)}


def test_missing_fields_are_empty() -> None:
    result = aggregate(BOARD, lichess=fake_lichess, stockfish=fake_stockfish)
    c4 = result.moves[2]  # Lichess seul
    nf3 = result.moves[3]  # Stockfish seul

    assert c4.games == 206316 and c4.score_cp is None
    assert nf3.score_cp == 40 and nf3.games is None


def test_lichess_down_gives_partial_table() -> None:
    result = aggregate(BOARD, lichess=lichess_down, stockfish=fake_stockfish)

    assert result.lichess_available is False
    assert result.stockfish_available is True
    assert [move.san for move in result.moves] == ["Nf3", "e4", "d4"]


def test_stockfish_down_gives_partial_table() -> None:
    result = aggregate(BOARD, lichess=fake_lichess, stockfish=stockfish_down)

    assert result.stockfish_available is False
    assert [move.san for move in result.moves] == ["e4", "d4", "c4"]  # 3 premiers seulement


def test_both_down_raises() -> None:
    with pytest.raises(AnalysisUnavailableError):
        aggregate(BOARD, lichess=lichess_down, stockfish=stockfish_down)