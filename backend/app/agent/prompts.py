"""Prompt du LLM rédacteur : règles fixes (message system) et données de l'analyse (message user)."""

from app.agent.state import AgentState
from app.schemas import AggregatedMove

# Règles identiques à chaque appel : plan du mentor (16/11) + ancrage
SYSTEM_PROMPT = """Tu es un professeur d'échecs qui s'adresse à un joueur débutant.
Rédige en français une réponse pédagogique à partir des DONNÉES fournies, en suivant ce plan :
1. Ouverture : nomme l'ouverture identifiée, ou indique qu'aucune ouverture n'a été identifiée.
2. Coups recommandés : présente les coups dans l'ordre du tableau, avec leurs sources et leur évaluation.
3. Fiches documentaires : présente le nom, le code ECO, les coups de référence et le lien de chaque fiche.
4. Vidéos : présente les vidéos. Une vidéo de type « general » porte sur les principes généraux
des ouvertures, pas sur l'ouverture identifiée.

Règles strictes :
- Utilise uniquement les DONNÉES fournies. Ne cite aucun coup, aucune ouverture
  et aucune évaluation qui n'y figurent pas.
- N'ajoute aucune explication stratégique : les données n'en contiennent pas.
- Si une partie n'a pas de données, dis-le en une phrase.
- Si un service est indisponible, dis simplement que l'information est momentanément
  indisponible : n'invente pas ce qu'il aurait fourni.
- 250 mots au maximum."""


def _format_move(move: AggregatedMove) -> str:
    """Une ligne du tableau des coups, lisible par le LLM."""
    if move.mate is not None:
        evaluation = f"mat en {move.mate}"
    elif move.score_cp is not None:
        evaluation = f"{move.score_cp / 100:+.2f}"  # centipions -> pions
    else:
        evaluation = "non évalué par Stockfish"
    if move.games is not None:
        popularity = f"{move.games} parties de maîtres"
    else:
        popularity = "absent des parties de maîtres"
    return f"- {move.san} | sources : {' + '.join(move.sources)} | évaluation : {evaluation} | {popularity}"


def build_user_message(state: AgentState) -> str:
    """Données de cette analyse : tout ce que les nœuds ont écrit dans l'état."""
    opening = state["opening"]
    lines = ["DONNÉES", f"Position (FEN) : {state['fen']}"]

    if opening is None:
        lines.append("Ouverture identifiée : aucune")
    else:
        lines.append(f"Ouverture identifiée : {opening.name} (ECO {opening.eco})")

    lines.append("Coups recommandés (évaluation en pions, du point de vue des blancs) :")
    lines += [_format_move(move) for move in state["moves"]] or ["- aucun coup"]

    lines.append("Fiches documentaires :")
    documents = state.get("documents", [])  # absent sur le chemin « non »
    lines += [
        f"- {doc.name} | ECO {doc.eco} | coups : {doc.moves} | source : {doc.source_url}"
        for doc in documents
    ] or ["- aucune fiche"]

    lines.append("Vidéos :")
    lines += [
        f"- [{video.kind}] {video.title} ({video.channel}) : {video.url}"
        for video in state["videos"]
    ] or ["- aucune vidéo"]

    unavailable = state.get("unavailable", [])
    lines.append(
        "Services indisponibles : " + (", ".join(unavailable) if unavailable else "aucun")
    )

    return "\n".join(lines)