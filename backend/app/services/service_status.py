"""Service d'état : dit quels services répondent, pour le bandeau de l'interface.

Entrée : aucune.
Sortie : ServicesStatus, l'état de chaque service (up, down ou unknown).
Erreur : aucune ; un service qui ne répond pas est signalé "down".

Chaque test est une question courte (« es-tu là ? »), sans analyse ni LLM.
Les noms sont ceux du champ `unavailable` de l'agent, plus "mongodb".
"""

import logging
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor

import chess
import chess.engine
import httpx
from pymilvus import MilvusClient

from app.config import (
    MILVUS_COLLECTION,
    MILVUS_TIMEOUT_S,
    MILVUS_URI,
    OLLAMA_BASE_URL,
    OLLAMA_MODEL,
    OLLAMA_STATUS_TIMEOUT_S,
    STOCKFISH_PATH,
    YOUTUBE_API_KEY,
)
from app.schemas import ServicesStatus, ServiceStatus
from app.services.cache import get_collection
from app.services.lichess import get_theoretical_moves

logger = logging.getLogger(__name__)


def check_lichess() -> bool:
    """Lichess renvoie les coups de la position de départ."""
    get_theoretical_moves(chess.Board())
    return True


def check_stockfish() -> bool:
    """Le programme Stockfish démarre et répond."""
    with chess.engine.SimpleEngine.popen_uci(STOCKFISH_PATH) as engine:
        engine.ping()
    return True


def check_rag() -> bool:
    """Milvus répond et contient la collection des fiches."""
    client = MilvusClient(uri=MILVUS_URI, timeout=MILVUS_TIMEOUT_S)
    try:
        return client.has_collection(MILVUS_COLLECTION)
    finally:
        client.close()


def check_llm() -> bool:
    """Ollama répond et possède le modèle utilisé par l'agent."""
    response = httpx.get(f"{OLLAMA_BASE_URL}/api/tags", timeout=OLLAMA_STATUS_TIMEOUT_S)
    response.raise_for_status()
    return any(model["name"] == OLLAMA_MODEL for model in response.json()["models"])


def check_mongodb() -> bool:
    """MongoDB répond à un ping."""
    get_collection().database.client.admin.command("ping")
    return True


CHECKS: dict[str, Callable[[], bool]] = {
    "lichess": check_lichess,
    "stockfish": check_stockfish,
    "rag": check_rag,
    "llm": check_llm,
    "mongodb": check_mongodb,
}


def _run(name: str, check: Callable[[], bool]) -> ServiceStatus:
    """Exécute un test ; toute erreur veut dire que le service n'est pas utilisable."""
    try:
        is_up = check()
    except Exception as error:  # noqa: BLE001 - chaque bibliothèque a ses propres erreurs
        logger.warning("État de %s : indisponible (%s)", name, type(error).__name__)
        is_up = False
    return ServiceStatus(name=name, state="up" if is_up else "down")


def get_services_status(checks: dict[str, Callable[[], bool]] | None = None) -> ServicesStatus:
    """Interroge tous les services en même temps : on n'attend que le plus lent.

    `checks` permet aux tests d'injecter de faux services.
    """
    checks = CHECKS if checks is None else checks
    with ThreadPoolExecutor(max_workers=len(checks)) as pool:
        services = list(pool.map(_run, checks.keys(), checks.values()))

    # YouTube : un vrai test consommerait du quota. Sans clé il est en panne,
    # avec une clé on ne sait pas : l'interface utilise la dernière analyse.
    youtube = "unknown" if YOUTUBE_API_KEY else "down"
    services.append(ServiceStatus(name="youtube", state=youtube))
    return ServicesStatus(services=services)
