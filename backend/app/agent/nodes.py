"""Nœuds de l'agent : chacun lit l'état, appelle un service, écrit son résultat.

Un nœud renvoie seulement les champs qu'il ajoute ; LangGraph les fusionne dans l'état.
Repli (sous-étape 5.5) : si un service est en panne, le nœud écrit une valeur vide
et ajoute le nom du service à `unavailable`, au lieu d'arrêter tout l'agent.
"""

import logging

import httpx
from langchain_ollama import ChatOllama
from ollama import ResponseError

from app.agent.prompts import SYSTEM_PROMPT, build_user_message
from app.agent.state import AgentState
from app.config import OLLAMA_BASE_URL, OLLAMA_MODEL
from app.schemas import AggregatedMove, Opening, OpeningDocument
from app.services.aggregator import AnalysisUnavailableError, aggregate
from app.services.cache import CacheUnavailableError, cache_key, read_cache, write_cache
from app.services.fen_validator import validate_fen
from app.services.vector_search import VectorSearchUnavailableError, search_openings
from app.services.youtube import YouTubeUnavailableError, general_videos, search_videos

logger = logging.getLogger(__name__)


def read_cache_node(state: AgentState) -> dict:
    """Lit `fen` -> appelle read_cache() -> écrit `cache`, et la réponse si elle est trouvée.

    FEN invalide : pas de repli, l'erreur remonte (422, faute du client).
    MongoDB en panne : on continue sans cache (décision du 22/12).
    """
    key = cache_key(validate_fen(state["fen"]))
    try:
        saved = read_cache(key)
    except CacheUnavailableError as error:
        logger.warning("Agent sans cache : %s", error)
        return {"cache": "down"}
    if saved is None:
        return {"cache": "miss"}

    # MongoDB renvoie du JSON : on recrée les objets que les autres nœuds attendent
    opening = saved["opening"]
    return {
        "cache": "hit",
        "opening": None if opening is None else Opening.model_validate(opening),
        "moves": [AggregatedMove.model_validate(move) for move in saved["moves"]],
        "documents": [OpeningDocument.model_validate(doc) for doc in saved["documents"]],
        "answer": saved["answer"],
    }


def analyze_node(state: AgentState) -> dict:
    """Lit `fen` -> appelle validate_fen() puis aggregate() -> écrit `opening` et `moves`.

    FEN invalide : pas de repli, l'erreur remonte (422, faute du client).
    Lichess et Stockfish en panne : aucun coup, on continue (décision du 21/12).
    """
    board = validate_fen(state["fen"])
    try:
        analysis = aggregate(board)
    except AnalysisUnavailableError as error:
        logger.warning("Agent sans analyse : %s", error)
        return {"opening": None, "moves": [], "unavailable": ["lichess", "stockfish"]}

    missing = [
        name
        for name, available in (
            ("lichess", analysis.lichess_available),
            ("stockfish", analysis.stockfish_available),
        )
        if not available
    ]
    return {"opening": analysis.opening, "moves": analysis.moves, "unavailable": missing}


def documents_node(state: AgentState) -> dict:
    """Lit `opening` -> appelle search_openings() -> écrit `documents`.

    Atteint seulement si une ouverture est identifiée (transition conditionnelle).
    On cherche avec le nom anglais donné par Lichess, ex. « Italian Game ».
    """
    try:
        result = search_openings(state["opening"].name)
    except VectorSearchUnavailableError as error:
        logger.warning("Agent sans documents : %s", error)
        return {"documents": [], "unavailable": ["rag"]}
    return {"documents": result.results}


def videos_node(state: AgentState) -> dict:
    """Lit `opening` -> appelle search_videos() ou general_videos() -> écrit `videos`."""
    opening = state["opening"]
    try:
        if opening is None:
            result = general_videos()  # pas d'ouverture : 3 vidéos générales
        else:
            result = search_videos(opening.name)  # ouverture : vidéos ciblées d'abord
    except YouTubeUnavailableError as error:
        logger.warning("Agent sans vidéos : %s", error)
        return {"videos": [], "unavailable": ["youtube"]}
    return {"videos": result.videos}


def get_llm() -> ChatOllama:
    """Client du serveur Ollama. Température 0 : réponse la plus fidèle et reproductible."""
    return ChatOllama(model=OLLAMA_MODEL, base_url=OLLAMA_BASE_URL, temperature=0)


def write_node(state: AgentState) -> dict:
    """Lit tout l'état -> appelle le LLM (un seul appel) -> écrit `answer`.

    Ollama en panne : `answer = None`, les données structurées restent disponibles.
    """
    messages = [
        ("system", SYSTEM_PROMPT),  # règles identiques à chaque appel
        ("user", build_user_message(state)),  # données de cette analyse
    ]
    try:
        response = get_llm().invoke(messages)
    except (ConnectionError, httpx.HTTPError, ResponseError) as error:
        logger.warning("Agent sans rédaction : %s", error)
        return {"answer": None, "unavailable": ["llm"]}
    return {"answer": response.content}


def write_cache_node(state: AgentState) -> dict:
    """Lit `cache` et `unavailable` -> appelle write_cache() si la réponse est complète.

    Les vidéos ne sont pas enregistrées : elles sont renouvelées à chaque demande.
    """
    if state["cache"] == "down":  # MongoDB déjà en panne à la lecture : inutile de réessayer
        return {}
    if state["unavailable"]:  # réponse partielle : la garder 7 jours figerait la panne
        logger.info("Réponse partielle non mise en cache : %s", state["unavailable"])
        return {}

    opening = state["opening"]
    response = {
        "opening": None if opening is None else opening.model_dump(mode="json"),
        "moves": [move.model_dump(mode="json") for move in state["moves"]],
        "documents": [doc.model_dump(mode="json") for doc in state.get("documents", [])],
        "answer": state["answer"],
    }
    try:
        write_cache(cache_key(validate_fen(state["fen"])), response)
    except CacheUnavailableError as error:
        logger.warning("Réponse non mise en cache : %s", error)
    return {}