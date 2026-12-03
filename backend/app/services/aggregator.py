"""Service d'agrégation (le chef d'équipe) : Lichess + Stockfish dans un tableau commun.

Interroger systématiquement les deux
services, garder les 3 meilleures recommandations de chacun, les fusionner,
les dédoublonner et laisser vides les champs qu'une source ne fournit pas.

Ordre des lignes (choix d'Isabelle, pour un apprenant) :
1. coups proposés par les deux sources (ordre Stockfish),
2. Lichess seul (ordre Lichess), 3. Stockfish seul (ordre Stockfish).
Le rang de chaque coup chez chaque source est conservé (lichess_rank, stockfish_rank).

Si une seule source est indisponible : tableau partiel (l'apprenant continue).
Si les deux le sont : AnalysisUnavailableError, traduite en 503.
"""

import logging

import chess

from app.config import AGGREGATE_TOP_N
from app.schemas import AggregatedAnalysis, AggregatedMove
from app.services.lichess import LichessUnavailableError, get_theoretical_moves
from app.services.stockfish import StockfishUnavailableError, analyse_position

logger = logging.getLogger(__name__)


class AnalysisUnavailableError(Exception):
    """Ni Lichess ni Stockfish n'ont pu répondre."""


def aggregate(
    board: chess.Board,
    lichess=get_theoretical_moves,
    stockfish=analyse_position,
) -> AggregatedAnalysis:
    """Tableau commun des recommandations de Lichess et de Stockfish.

    `lichess` et `stockfish` permettent aux tests d'injecter des faux collègues.
    """
    try:
        theory = lichess(board)
    except LichessUnavailableError as error:
        logger.warning("Agrégation sans Lichess : %s", error)
        theory = None

    try:
        engine = stockfish(board)
    except StockfishUnavailableError as error:
        logger.warning("Agrégation sans Stockfish : %s", error)
        engine = None

    if theory is None and engine is None:
        raise AnalysisUnavailableError("Lichess et Stockfish sont indisponibles")

    lichess_moves = theory.moves[:AGGREGATE_TOP_N] if theory else []
    engine_moves = engine.moves[:AGGREGATE_TOP_N] if engine else []
    by_lichess = {move.uci: move for move in lichess_moves}
    by_engine = {move.uci: move for move in engine_moves}
    lichess_rank = {move.uci: rank for rank, move in enumerate(lichess_moves, start=1)}
    engine_rank = {move.uci: rank for rank, move in enumerate(engine_moves, start=1)}

    both = [m.uci for m in engine_moves if m.uci in by_lichess]
    lichess_only = [m.uci for m in lichess_moves if m.uci not in by_engine]
    engine_only = [m.uci for m in engine_moves if m.uci not in by_lichess]

    rows = []
    for uci in both + lichess_only + engine_only:
        theory_move = by_lichess.get(uci)
        engine_move = by_engine.get(uci)
        rows.append(
            AggregatedMove(
                uci=uci,
                san=(theory_move or engine_move).san,
                sources=[
                    name
                    for name, move in (("lichess", theory_move), ("stockfish", engine_move))
                    if move
                ],
                lichess_rank=lichess_rank.get(uci),
                stockfish_rank=engine_rank.get(uci),
                games=theory_move.games if theory_move else None,
                white_pct=theory_move.white_pct if theory_move else None,
                draws_pct=theory_move.draws_pct if theory_move else None,
                black_pct=theory_move.black_pct if theory_move else None,
                opening=theory_move.opening if theory_move else None,
                score_cp=engine_move.score_cp if engine_move else None,
                mate=engine_move.mate if engine_move else None,
                pv=engine_move.pv if engine_move else None,
            )
        )

    return AggregatedAnalysis(
        fen=board.fen(),
        opening=theory.opening if theory else None,
        lichess_available=theory is not None,
        stockfish_available=engine is not None,
        moves=rows,
    )