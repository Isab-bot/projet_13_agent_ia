"""Service Stockfish : analyse d'une position par le moteur (l'analyste).

Entrée : un chess.Board déjà validé (sous-étape 2.1), et en option une liste de
         coups à évaluer (ex. les coups théoriques de Lichess).
Sortie : EngineAnalysis, les meilleurs coups du meilleur au moins bon.
Erreur : StockfishUnavailableError (programme introuvable ou planté),
         traduite en 503 par app/exceptions.py.

Bibliothèque : chess.engine (python-chess), choisie à la place du paquet
`stockfish` : elle reçoit le Board et évalue des coups donnés (root_moves).
"""

import logging

import chess
import chess.engine

from app.config import STOCKFISH_DEPTH, STOCKFISH_MULTIPV, STOCKFISH_PATH
from app.schemas import EngineAnalysis, EngineMove

logger = logging.getLogger(__name__)

PV_LENGTH = 5  # nombre de demi-coups gardés dans la variante principale


class StockfishUnavailableError(Exception):
    """Stockfish n'a pas pu analyser la position."""


def _to_engine_move(board: chess.Board, info: dict) -> EngineMove:
    """Convertit une ligne d'analyse du moteur en EngineMove."""
    pv = info["pv"][:PV_LENGTH]
    score = info["score"].white()  # toujours du point de vue des blancs
    line = board.copy()
    pv_san = []
    for move in pv:
        pv_san.append(line.san(move))
        line.push(move)
    return EngineMove(
        uci=pv[0].uci(),
        san=pv_san[0],
        score_cp=score.score(),
        mate=score.mate(),
        pv=pv_san,
    )


def _analyse(board, engine, moves) -> list[dict]:
    limit = chess.engine.Limit(depth=STOCKFISH_DEPTH)
    multipv = len(moves) if moves else STOCKFISH_MULTIPV
    return engine.analyse(board, limit, multipv=multipv, root_moves=moves)


def analyse_position(
    board: chess.Board,
    moves: list[chess.Move] | None = None,
    engine=None,
) -> EngineAnalysis:
    """Meilleurs coups de la position, ou évaluation des `moves` donnés.

    `engine` permet aux tests d'injecter un faux moteur (aucun programme lancé).
    """
    if board.is_game_over():  # mat ou pat : plus aucun coup à analyser
        return EngineAnalysis(fen=board.fen(), depth=0, moves=[])

    try:
        if engine is None:
            # with : Stockfish est fermé à la fin, même en cas d'erreur
            with chess.engine.SimpleEngine.popen_uci(STOCKFISH_PATH) as own_engine:
                infos = _analyse(board, own_engine, moves)
        else:
            infos = _analyse(board, engine, moves)
    except FileNotFoundError as error:
        logger.error("Stockfish : programme introuvable (%s)", STOCKFISH_PATH)
        raise StockfishUnavailableError("Stockfish est introuvable") from error
    except (chess.engine.EngineError, chess.engine.EngineTerminatedError, OSError) as error:
        logger.error("Stockfish : erreur du moteur : %s", error)
        raise StockfishUnavailableError("Stockfish n'a pas pu analyser la position") from error

    return EngineAnalysis(
        fen=board.fen(),
        depth=STOCKFISH_DEPTH,
        moves=[_to_engine_move(board, info) for info in infos if info.get("pv")],
    )