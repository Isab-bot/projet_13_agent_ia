"""Observation : faire tourner l'agent complet (avec le LLM) sur deux positions réelles.

But : lire la réponse rédigée et comparer le temps d'un cache miss et d'un cache hit (étape 6).
Chaque position est demandée deux fois de suite.
Lancement (depuis backend/) : uv run python -m scripts.observe_agent
Prérequis : Milvus et MongoDB démarrés (docker compose up -d standalone mongodb), Ollama lancé, Stockfish et .env.
Coût : environ 3 recherches YouTube (2 ciblées + réserve générale, si elle est vide).
"""

import time

from app.agent.graph import build_graph

POSITIONS = {
    # Après 1.e4 e5 2.Nf3 Nc6 3.Bc4 : Lichess doit reconnaître une ouverture -> chemin « oui »
    "avec ouverture": "r1bqkbnr/pppp1ppp/2n5/4p3/2B1P3/5N2/PPPP1PPP/RNBQK2R b KQkq - 3 3",
    # Position de départ : Lichess ne lui donne pas de nom -> chemin « non »
    "sans ouverture": "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1",
}


def show(state: dict) -> None:
    """Affiche les champs de l'état final, puis la réponse rédigée par le LLM."""
    print(f"cache     : {state['cache']}")
    print(f"unavailable : {state['unavailable']}")
    print(f"opening   : {state['opening']}")
    print(f"moves     : {[move.san for move in state['moves']]}")
    if "documents" in state:
        print(f"documents : {[doc.name for doc in state['documents']]}")
    else:
        print("documents : (absent : nœud Documents non exécuté)")
    print("videos    :")
    for video in state["videos"]:
        print(f"  [{video.kind}] {video.title} ({video.channel})")
    print("\n--- Réponse du LLM ---")
    print(state["answer"])


def main() -> None:
    agent = build_graph()
    for label, fen in POSITIONS.items():
        for request in ("1re demande", "2e demande"):
            print(f"\n=== Position {label}, {request} ===")
            start = time.perf_counter()
            state = agent.invoke({"fen": fen})
            elapsed = time.perf_counter() - start
            show(state)
            print(f"\nTemps total de l'agent : {elapsed:.1f} s")


if __name__ == "__main__":
    main()