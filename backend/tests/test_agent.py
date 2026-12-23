"""Tests du graphe de l'agent (étape 5) : scénarios et replis, sans réseau, sans moteur, sans LLM.

monkeypatch remplace chaque service par un faux, et le LLM par un faux LLM
qui renvoie un texte fixe et garde les messages reçus.
"""

from types import SimpleNamespace

import httpx
import pytest

from app.agent import nodes
from app.agent.graph import build_graph
from app.schemas import (
    AggregatedAnalysis,
    AggregatedMove,
    Opening,
    OpeningDocument,
    VectorSearchResult,
    Video,
    VideoSearchResult,
)
from app.services.aggregator import AnalysisUnavailableError
from app.services.fen_validator import InvalidFENError
from app.services.vector_search import VectorSearchUnavailableError
from app.services.youtube import YouTubeUnavailableError

ITALIAN_FEN = "r1bqkbnr/pppp1ppp/2n5/4p3/2B1P3/5N2/PPPP1PPP/RNBQK2R b KQkq - 3 3"
START_FEN = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"
ITALIAN = Opening(eco="C50", name="Italian Game")
BC5 = AggregatedMove(
    uci="f8c5", san="Bc5", sources=["lichess", "stockfish"], games=26897,
    white_pct=27.0, draws_pct=51.0, black_pct=22.0, opening=None, score_cp=10,
    mate=None, pv=["Bc5"], lichess_rank=1, stockfish_rank=1,
)
FICHE = OpeningDocument(
    name="Partie italienne (Italian Game)", eco="C50", moves="1.e4 e5 2.Nf3 Nc6 3.Bc4",
    source_url="https://ficgs.com/wikichess_45.html", score=0.54,
)


def video(kind: str) -> Video:
    return Video(
        video_id="v", title=f"Vidéo {kind}", channel="Chaîne", url="https://youtu.be/v",
        embed_url="https://www.youtube.com/embed/v", kind=kind,
    )


class FakeLLM:
    """Faux LLM : renvoie un texte fixe et garde les messages reçus."""

    def __init__(self):
        self.messages = None

    def invoke(self, messages):
        self.messages = messages
        return SimpleNamespace(content="Réponse rédigée")


def analysis(opening, lichess=True, stockfish=True):
    return AggregatedAnalysis(
        fen="f", opening=opening, lichess_available=lichess,
        stockfish_available=stockfish, moves=[BC5],
    )


def raise_(error):
    def fake(*args, **kwargs):
        raise error
    return fake


@pytest.fixture
def llm(monkeypatch) -> FakeLLM:
    """Services qui répondent tous (avec ouverture), et un faux LLM."""
    fake = FakeLLM()
    monkeypatch.setattr(nodes, "aggregate", lambda board: analysis(ITALIAN))
    monkeypatch.setattr(
        nodes, "search_openings", lambda name: VectorSearchResult(query=name, results=[FICHE])
    )
    monkeypatch.setattr(
        nodes, "search_videos",
        lambda name: VideoSearchResult(opening=name, query=name, videos=[video("opening")]),
    )
    monkeypatch.setattr(
        nodes, "general_videos",
        lambda: VideoSearchResult(opening=None, query="g", videos=[video("general")]),
    )
    monkeypatch.setattr(nodes, "get_llm", lambda: fake)
    # Faux cache, toujours vide : les tests ne doivent jamais écrire dans le vrai MongoDB
    monkeypatch.setattr(nodes, "read_cache", lambda key: None)
    monkeypatch.setattr(nodes, "write_cache", lambda key, response: None)
    return fake


def run(fen: str = ITALIAN_FEN) -> dict:
    return build_graph().invoke({"fen": fen})


# --- Scénarios nominaux -----------------------------------------------------


def test_with_opening_uses_rag_and_targeted_videos(llm) -> None:
    state = run()
    assert state["opening"] == ITALIAN
    assert state["documents"] == [FICHE]
    assert state["videos"][0].kind == "opening"
    assert state["answer"] == "Réponse rédigée"
    assert state["unavailable"] == []


def test_without_opening_skips_rag_and_uses_general_videos(llm, monkeypatch) -> None:
    monkeypatch.setattr(nodes, "aggregate", lambda board: analysis(None))
    state = run(START_FEN)
    assert "documents" not in state  # nœud Documents non exécuté
    assert state["videos"][0].kind == "general"
    assert state["answer"] == "Réponse rédigée"


def test_llm_receives_system_rules_and_state_data(llm) -> None:
    run()
    (role_system, system), (role_user, user) = llm.messages
    assert (role_system, role_user) == ("system", "user")
    assert "Utilise uniquement les DONNÉES fournies" in system
    assert "Italian Game (ECO C50)" in user
    assert "Services indisponibles : aucun" in user


def test_invalid_fen_is_not_a_fallback(llm) -> None:
    with pytest.raises(InvalidFENError):
        run("8/8/8/8/8/8/8/8 w - - 0 1")  # faute du client : 422 côté route


# --- Replis (un service en panne ne bloque pas la réponse) ------------------


def test_youtube_down_gives_answer_without_videos(llm, monkeypatch) -> None:
    monkeypatch.setattr(nodes, "search_videos", raise_(YouTubeUnavailableError("panne")))
    state = run()
    assert state["videos"] == []
    assert state["unavailable"] == ["youtube"]
    assert state["answer"] == "Réponse rédigée"
    # Les vidéos sont cherchées après la rédaction : le LLM ne connaît pas cette panne
    assert "Services indisponibles : aucun" in llm.messages[1][1]


def test_milvus_down_gives_answer_without_documents(llm, monkeypatch) -> None:
    monkeypatch.setattr(nodes, "search_openings", raise_(VectorSearchUnavailableError("panne")))
    state = run()
    assert state["documents"] == []
    assert state["unavailable"] == ["rag"]
    assert state["videos"][0].kind == "opening"  # les autres services continuent


def test_lichess_alone_down_is_reported(llm, monkeypatch) -> None:
    monkeypatch.setattr(nodes, "aggregate", lambda board: analysis(None, lichess=False))
    state = run()
    assert state["unavailable"] == ["lichess"]
    assert state["moves"] == [BC5]  # coups de Stockfish seuls (200 partiel de l'étape 2)


def test_no_analysis_continues_with_general_videos(llm, monkeypatch) -> None:
    monkeypatch.setattr(nodes, "aggregate", raise_(AnalysisUnavailableError("panne")))
    state = run()
    assert state["moves"] == []
    assert state["opening"] is None
    assert state["videos"][0].kind == "general"  # décision du 21/12 : on continue
    assert state["unavailable"] == ["lichess", "stockfish"]


def test_llm_down_keeps_structured_data(llm, monkeypatch) -> None:
    class DownLLM:
        def invoke(self, messages):
            raise httpx.ConnectError("Connection refused")

    monkeypatch.setattr(nodes, "get_llm", lambda: DownLLM())
    state = run()
    assert state["answer"] is None
    assert state["unavailable"] == ["llm"]
    assert state["moves"] == [BC5]  # les données restent disponibles pour Angular


def test_several_failures_are_all_reported(llm, monkeypatch) -> None:
    monkeypatch.setattr(nodes, "search_openings", raise_(VectorSearchUnavailableError("p")))
    monkeypatch.setattr(nodes, "search_videos", raise_(YouTubeUnavailableError("p")))
    state = run()
    assert state["unavailable"] == ["rag", "youtube"]  # le réducteur ajoute, il ne remplace pas