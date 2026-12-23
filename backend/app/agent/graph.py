"""Graphe de l'agent : assemble les nœuds et les transitions."""

from langgraph.graph import END, START, StateGraph

from app.agent.nodes import (
    analyze_node,
    documents_node,
    read_cache_node,
    videos_node,
    write_cache_node,
    write_node,
)
from app.agent.state import AgentState


def route_after_cache(state: AgentState) -> str:
    """Transition conditionnelle : lit `cache` -> choisit le nœud suivant."""
    if state["cache"] == "hit":
        return "videos"  # réponse déjà connue : il ne manque que les vidéos
    return "analyze"


def route_after_analyze(state: AgentState) -> str:
    """Transition conditionnelle : lit `opening` -> choisit le nœud suivant."""
    if state["opening"] is None:
        return "write"  # pas d'ouverture : on saute le RAG
    return "documents"


def build_graph():
    """Construit et compile le graphe : 6 nœuds, un seul appel au LLM (write)."""
    graph = StateGraph(AgentState)

    # Nœuds : un nom -> une fonction de nodes.py
    graph.add_node("read_cache", read_cache_node)
    graph.add_node("analyze", analyze_node)
    graph.add_node("documents", documents_node)
    graph.add_node("write", write_node)
    graph.add_node("write_cache", write_cache_node)
    graph.add_node("videos", videos_node)

    # Transitions
    graph.add_edge(START, "read_cache")
    graph.add_conditional_edges("read_cache", route_after_cache, ["videos", "analyze"])
    graph.add_conditional_edges("analyze", route_after_analyze, ["documents", "write"])
    graph.add_edge("documents", "write")
    graph.add_edge("write", "write_cache")
    graph.add_edge("write_cache", "videos")
    graph.add_edge("videos", END)

    return graph.compile()