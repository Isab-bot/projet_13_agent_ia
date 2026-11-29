"""Schémas Pydantic : forme des données échangées par l'API."""

from pydantic import BaseModel


class HealthResponse(BaseModel):
    """Réponse de la route /api/v1/healthcheck."""

    status: str
    api_version: str

   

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