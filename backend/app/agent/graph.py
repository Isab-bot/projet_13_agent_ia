"""Graphe de l'agent : assemble les nœuds et les transitions."""

from langgraph.graph import END, START, StateGraph

from app.agent.nodes import analyze_node, documents_node, videos_node
from app.agent.state import AgentState


def route_after_analyze(state: AgentState) -> str:
    """Transition conditionnelle : lit `opening` -> choisit le nœud suivant."""
    if state["opening"] is None:
        return "videos"  # pas d'ouverture : on saute le RAG
    return "documents"


def build_graph():
    """Construit et compile le graphe (sans LLM pour l'instant : sous-étape 5.2)."""
    graph = StateGraph(AgentState)

    # Nœuds : un nom -> une fonction de nodes.py
    graph.add_node("analyze", analyze_node)
    graph.add_node("documents", documents_node)
    graph.add_node("videos", videos_node)

    # Transitions
    graph.add_edge(START, "analyze")
    graph.add_conditional_edges("analyze", route_after_analyze, ["documents", "videos"])
    graph.add_edge("documents", "videos")
    graph.add_edge("videos", END)  # le nœud Rédiger (LLM) s'insérera ici en 5.3

    return graph.compile()