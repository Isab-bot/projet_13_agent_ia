"""Schémas Pydantic : forme des données échangées par l'API."""

from typing import Literal

from pydantic import BaseModel


class HealthResponse(BaseModel):
    """Réponse de la route /api/v1/healthcheck."""

    status: str
    api_version: str


class ServiceStatus(BaseModel):
    """État d'un service, pour le bandeau de l'interface (étape 7)."""

    name: str  # "lichess", "stockfish", "rag", "llm", "mongodb" ou "youtube"
    state: Literal["up", "down", "unknown"]  # unknown = non testé


class ServicesStatus(BaseModel):
    """Réponse de la route /api/v1/status."""

    services: list[ServiceStatus]


# --- Lichess (sous-étape 2.3) ----------------------------------------------


class Opening(BaseModel):
    """Ouverture identifiée par Lichess."""

    eco: str  # code ECO, ex. "B00"
    name: str  # ex. "King's Pawn Game"


class TheoreticalMove(BaseModel):
    """Un coup théorique et ses statistiques en parties de maîtres."""

    uci: str  # ex. "e2e4"
    san: str  # ex. "e4"
    average_rating: int  # Elo moyen des joueurs ayant joué ce coup
    games: int  # nombre de parties : indique le poids des pourcentages
    white_pct: float
    draws_pct: float
    black_pct: float
    opening: Opening | None  # ouverture après ce coup


class TheoreticalMovesResult(BaseModel):
    """Réponse du service Lichess pour une position."""

    fen: str
    games: int
    white_pct: float
    draws_pct: float
    black_pct: float
    opening: Opening | None  # None si la position n'a pas de nom (ex. départ)
    moves: list[TheoreticalMove]  # liste vide = aucun coup théorique 

    

# --- Stockfish (sous-étape 2.5) --------------------------------------------


class EngineMove(BaseModel):
    """Un coup analysé par Stockfish (évaluation du point de vue des blancs)."""

    uci: str  # ex. "e2e4"
    san: str  # ex. "e4"
    score_cp: int | None  # centipawns ; None quand un mat est annoncé
    mate: int | None  # mat en N coups (positif : les blancs matent) ; None sinon
    pv: list[str]  # début de la variante principale, en SAN


class EngineAnalysis(BaseModel):
    """Réponse du service Stockfish pour une position."""

    fen: str
    depth: int
    moves: list[EngineMove]  # du meilleur au moins bon ; vide si la partie est finie

    

# --- Agrégation (sous-étape 2.8) --------------------------------------------


class AggregatedMove(BaseModel):
    """Une ligne du tableau commun ; champs vides (None) si la source ne fournit rien."""

    uci: str
    san: str
    sources: list[str]  # "lichess", "stockfish" ou les deux
    # Lichess (popularité chez les maîtres)
    games: int | None
    white_pct: float | None
    draws_pct: float | None
    black_pct: float | None
    opening: Opening | None
    # Stockfish (qualité calculée, point de vue des blancs)
    score_cp: int | None
    mate: int | None
    pv: list[str] | None
    lichess_rank: int | None  # place du coup chez Lichess (1 = le plus joué)
    stockfish_rank: int | None  # place du coup chez Stockfish (1 = le meilleur calculé)


class AggregatedAnalysis(BaseModel):
    """Réponse du chef d'équipe : un tableau commun aux deux sources."""

    fen: str
    opening: Opening | None  # ouverture de la position (Lichess)
    lichess_available: bool
    stockfish_available: bool
    moves: list[AggregatedMove]  # les deux sources d'abord, puis Lichess seul, puis Stockfish seul

    

# --- Recherche vectorielle WikiChess (sous-étape 3.7) -------------------------


class OpeningDocument(BaseModel):
    """Une fiche d'ouverture retrouvée dans Milvus."""

    name: str  # ex. "Partie italienne (Italian Game)"
    eco: str  # ex. "C50"
    moves: str  # ex. "1.e4 e5 2.Nf3 Nc6 3.Bc4"
    source_url: str  # page WikiChess (FICGS) d'où vient la fiche
    score: float  # similarité cosinus avec la question (1 = même direction)


class VectorSearchResult(BaseModel):
    """Réponse du service de recherche vectorielle pour une question."""

    query: str
    results: list[OpeningDocument]  # du plus proche au moins proche

# --- Vidéos YouTube (étape 4) --------------------------------------------------


class Video(BaseModel):
    """Une vidéo explicative retrouvée sur YouTube."""

    video_id: str  # identifiant YouTube, ex. "2miolLK8DiI"
    title: str  # titre décodé (&#39; -> ')
    channel: str  # nom de la chaîne
    url: str  # lien à afficher (exigé par la consigne)
    embed_url: str  # lecture intégrée dans l'interface (bonus de la consigne)
    kind: Literal["opening", "general"]  # sur l'ouverture demandée, ou recommandation générale


class VideoSearchResult(BaseModel):
    """Réponse du service YouTube : 3 vidéos, ciblées d'abord, puis générales."""

    opening: str | None  # nom de l'ouverture, ex. "Sicilian Defense" ; None = vidéos générales
    query: str  # requête ciblée envoyée à YouTube (ou requête générale si pas d'ouverture)
    videos: list[Video]  # 3 vidéos (moins seulement si YouTube n'en fournit pas assez)

# --- Agent LangGraph (étape 5) --------------------------------------------------


class AgentResponse(BaseModel):
    """Réponse de l'agent : le texte rédigé par le LLM + les données structurées.

    Les données servent à l'affichage indépendant dans Angular (bilan de mentorat du 15/12).
    """

    fen: str
    opening: Opening | None  # None = aucune ouverture identifiée
    moves: list[AggregatedMove]  # tableau commun Lichess + Stockfish
    documents: list[OpeningDocument]  # vide si aucune ouverture (RAG non sollicité)
    videos: list[Video]  # toujours 3 vidéos, ciblées ou générales
    answer: str | None  # réponse rédigée par le LLM (Ollama) ; None si le LLM est indisponible
    unavailable: list[str]  # services en panne : "lichess", "stockfish", "rag", "youtube", "llm"