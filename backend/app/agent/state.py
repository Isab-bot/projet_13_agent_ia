"""État de l'agent : le dossier commun que les nœuds lisent et complètent."""

from typing import NotRequired, TypedDict

from app.schemas import AggregatedMove, Opening, OpeningDocument, Video


class AgentState(TypedDict):
    """Seul `fen` est fourni au départ ; chaque autre champ est écrit par un nœud."""

    fen: str  # entrée : la position demandée
    opening: NotRequired[Opening | None]  # écrit par Analyser ; None = pas d'ouverture
    moves: NotRequired[list[AggregatedMove]]  # écrit par Analyser (Lichess + Stockfish)
    documents: NotRequired[list[OpeningDocument]]  # écrit par Documents ; absent si pas d'ouverture
    videos: NotRequired[list[Video]]  # écrit par Vidéos
    answer: NotRequired[str]  # écrit par Rédiger (sous-étape 5.3)