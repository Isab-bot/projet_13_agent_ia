"""Nœuds de l'agent : chacun lit l'état, appelle un service, écrit son résultat.

Un nœud renvoie seulement les champs qu'il ajoute ; LangGraph les fusionne dans l'état.
"""

from langchain_ollama import ChatOllama

from app.agent.prompts import SYSTEM_PROMPT, build_user_message
from app.agent.state import AgentState
from app.config import OLLAMA_BASE_URL, OLLAMA_MODEL
from app.services.aggregator import aggregate
from app.services.fen_validator import validate_fen
from app.services.vector_search import search_openings
from app.services.youtube import general_videos, search_videos


def analyze_node(state: AgentState) -> dict:
    """Lit `fen` -> appelle validate_fen() puis aggregate() -> écrit `opening` et `moves`."""
    analysis = aggregate(validate_fen(state["fen"]))
    return {"opening": analysis.opening, "moves": analysis.moves}


def documents_node(state: AgentState) -> dict:
    """Lit `opening` -> appelle search_openings() -> écrit `documents`.

    Atteint seulement si une ouverture est identifiée (transition conditionnelle).
    On cherche avec le nom anglais donné par Lichess, ex. « Italian Game ».
    """
    result = search_openings(state["opening"].name)
    return {"documents": result.results}


def videos_node(state: AgentState) -> dict:
    """Lit `opening` -> appelle search_videos() ou general_videos() -> écrit `videos`."""
    opening = state["opening"]
    if opening is None:
        result = general_videos()  # pas d'ouverture : 3 vidéos générales
    else:
        result = search_videos(opening.name)  # ouverture : vidéos ciblées d'abord
    return {"videos": result.videos}


def get_llm() -> ChatOllama:
    """Client du serveur Ollama. Température 0 : réponse la plus fidèle et reproductible."""
    return ChatOllama(model=OLLAMA_MODEL, base_url=OLLAMA_BASE_URL, temperature=0)


def write_node(state: AgentState) -> dict:
    """Lit tout l'état -> appelle le LLM (un seul appel) -> écrit `answer`."""
    messages = [
        ("system", SYSTEM_PROMPT),  # règles identiques à chaque appel
        ("user", build_user_message(state)),  # données de cette analyse
    ]
    response = get_llm().invoke(messages)
    return {"answer": response.content}