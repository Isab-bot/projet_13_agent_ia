"""Mesure : temps de calcul et stabilité du meilleur coup selon la profondeur.

But : justifier le réglage STOCKFISH_DEPTH (sous-étape 2.7).
Lancement (depuis backend/) : uv run python -m scripts.measure_depth

Même idée que scripts/benchmark_api.py du Projet 8 : mesurer avant de décider.
"""

import time

import chess
import chess.engine

from app.config import STOCKFISH_MULTIPV, STOCKFISH_PATH

DEPTHS = [10, 12, 15, 18, 20]

POSITIONS = {
    "Départ": chess.STARTING_FEN,
    "Espagnole (1.e4 e5 2.Nf3 Nc6 3.Bb5)": (
        "r1bqkbnr/pppp1ppp/2n5/1B2p3/4P3/5N2/PPPP1PPP/RNBQK2R b KQkq - 3 3"
    ),
    "Sicilienne (1.e4 c5 2.Nf3 d6 3.d4)": (
        "rnbqkbnr/pp2pppp/3p4/2p5/3PP3/5N2/PPP2PPP/RNBQKB1R b KQkq - 0 3"
    ),
}


def main() -> None:
    print(f"Stockfish : {STOCKFISH_PATH} | MultiPV = {STOCKFISH_MULTIPV}\n")
    with chess.engine.SimpleEngine.popen_uci(STOCKFISH_PATH) as engine:
        for name, fen in POSITIONS.items():
            board = chess.Board(fen)
            print(name)
            print("  profondeur | temps (s) | meilleur coup | évaluation (cp, blancs)")
            for depth in DEPTHS:
                engine.configure({"Clear Hash": None})  # chaque mesure part de zéro
                start = time.perf_counter()
                infos = engine.analyse(
                    board, chess.engine.Limit(depth=depth), multipv=STOCKFISH_MULTIPV
                )
                elapsed = time.perf_counter() - start
                best = infos[0]
                move = board.san(best["pv"][0])
                score = best["score"].white().score()
                print(f"  {depth:>10} | {elapsed:>9.2f} | {move:>13} | {score}")
            print()


if __name__ == "__main__":
    main()