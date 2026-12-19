"""Observation : faire tourner le graphe (sans LLM) sur deux positions réelles.

But : voir l'état produit sur les deux chemins du graphe AVANT d'ajouter le LLM (sous-étape 5.2).
Lancement (depuis backend/) : uv run python -m scripts.observe_agent
Prérequis : Milvus démarré (docker compose up -d standalone), Stockfish et .env comme d'habitude.
Coût : jusqu'à 3 recherches YouTube (1 ciblée + réserve générale, si elle est vide).
"""

from app.agent.graph import build_graph

POSITIONS = {
    # Après 1.e4 e5 2.Nf3 Nc6 3.Bc4 : Lichess doit reconnaître une ouverture -> chemin « oui »
        "avec ouverture": "r1bqkbnr/pppp1ppp/2n5/4p3/2B1P3/5N2/PPPP1PPP/RNBQK2R b KQkq - 3 3",
    # Position de départ : Lichess ne lui donne pas de nom -> chemin « non »
    "sans ouverture": "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1",
}


def show(state: dict) -> None:
    """Affiche les champs de l'état final, un par un."""
    print(f"Champs présents : {sorted(state)}")
    print(f"opening   : {state['opening']}")
    print(f"moves     : {[move.san for move in state['moves']]}")
    if "documents" in state:
        print(f"documents : {[doc.name for doc in state['documents']]}")
    else:
        print("documents : (absent : nœud Documents non exécuté)")
    print("videos    :")
    for video in state["videos"]:
        print(f"  [{video.kind}] {video.title} ({video.channel})")


def main() -> None:
    agent = build_graph()
    for label, fen in POSITIONS.items():
        print(f"\n=== Position {label} ===")
        show(agent.invoke({"fen": fen}))


if __name__ == "__main__":
    main()