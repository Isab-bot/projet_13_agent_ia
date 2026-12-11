"""Point d'entrée de l'API FastAPI.

Crée l'application et expose les routes.
Étape 1 : seulement la route de santé (healthcheck).
"""

from typing import Annotated

from fastapi import APIRouter, FastAPI, Query

from app.config import (
    API_DESCRIPTION,
    API_PREFIX,
    API_TITLE,
    API_VERSION,
    VECTOR_SEARCH_MAX_K,
    VECTOR_SEARCH_TOP_K,
)
from app.exceptions import register_exception_handlers
from app.schemas import (
    AggregatedAnalysis,
    EngineAnalysis,
    HealthResponse,
    TheoreticalMovesResult,
    VectorSearchResult,
)
from app.services.aggregator import aggregate
from app.services.fen_validator import validate_fen
from app.services.lichess import get_theoretical_moves
from app.services.stockfish import analyse_position
from app.services.vector_search import search_openings

# --- Application -----------------------------------------------------------

app = FastAPI(
    title=API_TITLE,
    description=API_DESCRIPTION,
    version=API_VERSION,
)

# Exceptions métier -> réponses HTTP (voir app/exceptions.py)
register_exception_handlers(app)

# --- Routes versionnées (/api/v1/...) --------------------------------------

router = APIRouter(prefix=API_PREFIX)


@router.get(
    "/healthcheck",
    response_model=HealthResponse,
    summary="Vérifie que l'API est en vie",
    tags=["monitoring"],
)
def healthcheck() -> HealthResponse:
    """Signe de vie de l'API, appelé par le HEALTHCHECK Docker."""
    return HealthResponse(status="ok", api_version=API_VERSION)

@router.get(
    "/moves/{fen:path}",
    response_model=TheoreticalMovesResult,
    summary="Coups théoriques d'une position (Lichess, parties de maîtres)",
    tags=["lichess"],
)
def moves(fen: str) -> TheoreticalMovesResult:
    """Valide la FEN puis interroge Lichess.

    422 si la FEN est invalide, 503 si Lichess est indisponible.
    """
    board = validate_fen(fen)
    return get_theoretical_moves(board)

@router.get(
    "/evaluate/{fen:path}",
    response_model=EngineAnalysis,
    summary="Meilleurs coups et évaluation d'une position (Stockfish)",
    tags=["stockfish"],
)
def evaluate(fen: str) -> EngineAnalysis:
    """Valide la FEN puis la fait analyser par Stockfish.

    422 si la FEN est invalide, 503 si Stockfish est indisponible.
    """
    board = validate_fen(fen)
    return analyse_position(board)

@router.get(
    "/analyze/{fen:path}",
    response_model=AggregatedAnalysis,
    summary="Tableau commun Lichess + Stockfish pour une position",
    tags=["analyse"],
)
def analyze(fen: str) -> AggregatedAnalysis:
    """Valide la FEN puis demande au chef d'équipe le tableau commun.

    422 si la FEN est invalide, 503 si Lichess et Stockfish sont tous deux indisponibles.
    """
    board = validate_fen(fen)
    return aggregate(board)

@router.get(
    "/vector-search",
    response_model=VectorSearchResult,
    summary="Fiches d'ouvertures WikiChess les plus proches d'une question (Milvus)",
    tags=["rag"],
)
def vector_search(
    query: Annotated[
        str,
        Query(
            min_length=2,
            max_length=200,
            description="Question en texte libre, ex. « Partie italienne »",
        ),
    ],
    top_k: Annotated[
        int,
        Query(ge=1, le=VECTOR_SEARCH_MAX_K, description="Nombre de fiches renvoyées"),
    ] = VECTOR_SEARCH_TOP_K,
) -> VectorSearchResult:
    """Recherche vectorielle dans le corpus WikiChess.

    422 si la question est vide ou trop longue, ou top_k hors de 1 à 8 ;
    503 si Milvus est indisponible.
    """
    return search_openings(query, top_k=top_k)
app.include_router(router)


# --- Accueil ---------------------------------------------------------------


@app.get("/", include_in_schema=False)
def root() -> dict:
    """Page d'accueil minimaliste : indique où trouver la doc et le healthcheck."""
    return {
        "service": API_TITLE,
        "version": API_VERSION,
        "docs": "/docs",
        "health": f"{API_PREFIX}/healthcheck",
    }