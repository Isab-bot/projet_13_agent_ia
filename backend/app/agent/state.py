"""État de l'agent : le dossier commun que les nœuds lisent et complètent."""

import operator
from typing import Annotated, Literal, NotRequired, TypedDict

from app.schemas import AggregatedMove, Opening, OpeningDocument, Video


class AgentState(TypedDict):
    """Seul `fen` est fourni au départ ; chaque autre champ est écrit par un nœud."""

    fen: str  # entrée : la position demandée
    # Écrit par Lire le cache : réponse trouvée (hit), absente (miss) ou MongoDB en panne (down)
    cache: NotRequired[Literal["hit", "miss", "down"]]
    opening: NotRequired[Opening | None]  # écrit par Analyser ; None = pas d'ouverture
    moves: NotRequired[list[AggregatedMove]]  # écrit par Analyser (Lichess + Stockfish)
    documents: NotRequired[list[OpeningDocument]]  # écrit par Documents ; absent si pas d'ouverture
    videos: NotRequired[list[Video]]  # écrit par Vidéos
    answer: NotRequired[str | None]  # écrit par Rédiger ; None si le LLM est indisponible
    # Services en panne (repli, sous-étape 5.5) : chaque nœud AJOUTE à la liste,
    # grâce au réducteur operator.add, au lieu de remplacer ce qu'un autre nœud a écrit
    unavailable: Annotated[list[str], operator.add]