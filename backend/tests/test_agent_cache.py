"""Tests du cache dans le graphe de l'agent (étape 6) : hit, miss, réponse partielle, panne."""

import pytest

from app.agent import nodes
from app.agent.graph import build_graph
from app.schemas import AggregatedAnalysis, Opening, Video, VideoSearchResult
from app.services.cache import CacheUnavailableError
from app.services.youtube import YouTubeUnavailableError

START_FEN = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"
VIDEO = Video(
    video_id="v", title="Vidéo", channel="Chaîne", url="https://youtu.be/v",
    embed_url="https://www.youtube.com/embed/v", kind="general",
)


class FakeServices:
    """Compte les appels au LLM et garde le cache dans un dictionnaire."""

    def __init__(self):
        self.saved = {}
        self.llm_calls = 0

    def invoke(self, messages):  # rôle du LLM
        self.llm_calls += 1
        return type("Reponse", (), {"content": "Texte du LLM"})()


@pytest.fixture
def services(monkeypatch) -> FakeServices:
    fake = FakeServices()
    analysis = AggregatedAnalysis(
        fen="f", opening=None, lichess_available=True, stockfish_available=True, moves=[]
    )
    videos = VideoSearchResult(opening=None, query="g", videos=[VIDEO])
    monkeypatch.setattr(nodes, "aggregate", lambda board: analysis)
    monkeypatch.setattr(nodes, "general_videos", lambda: videos)
    monkeypatch.setattr(nodes, "search_videos", lambda name: videos)
    monkeypatch.setattr(nodes, "get_llm", lambda: fake)
    monkeypatch.setattr(nodes, "read_cache", fake.saved.get)
    monkeypatch.setattr(nodes, "write_cache", fake.saved.__setitem__)
    return fake


def run() -> dict:
    return build_graph().invoke({"fen": START_FEN})


def down(*args):
    raise CacheUnavailableError("panne")


def test_second_request_is_a_hit_without_llm(services) -> None:
    first, second = run(), run()
    assert (first["cache"], second["cache"]) == ("miss", "hit")
    assert services.llm_calls == 1  # le LLM n'est pas rappelé
    assert second["answer"] == first["answer"]
    assert second["videos"] == [VIDEO]  # les vidéos sont toujours cherchées


def test_hit_gives_back_the_opening_as_an_object(services) -> None:
    key = nodes.cache_key(nodes.validate_fen(START_FEN))
    services.saved[key] = {
        "opening": {"eco": "C50", "name": "Italian Game"},
        "moves": [], "documents": [], "answer": "Texte",
    }
    assert run()["opening"] == Opening(eco="C50", name="Italian Game")


def test_videos_are_not_saved(services) -> None:
    run()
    (response,) = services.saved.values()
    assert set(response) == {"opening", "moves", "documents", "answer"}


def test_partial_response_is_not_saved(services, monkeypatch) -> None:
    class DownLLM:
        def invoke(self, messages):
            raise ConnectionError("Ollama arrêté")

    monkeypatch.setattr(nodes, "get_llm", lambda: DownLLM())
    assert run()["unavailable"] == ["llm"]
    assert services.saved == {}


def test_youtube_down_does_not_prevent_saving(services, monkeypatch) -> None:
    def youtube_down():
        raise YouTubeUnavailableError("panne")

    monkeypatch.setattr(nodes, "general_videos", youtube_down)
    assert run()["unavailable"] == ["youtube"]
    assert len(services.saved) == 1


def test_mongodb_down_gives_a_complete_answer(services, monkeypatch) -> None:
    writes = []
    monkeypatch.setattr(nodes, "read_cache", down)
    monkeypatch.setattr(nodes, "write_cache", lambda key, response: writes.append(key))
    state = run()
    assert state["cache"] == "down"
    assert state["answer"] == "Texte du LLM"
    assert state["unavailable"] == []  # l'utilisateur ne perd aucune donnée
    assert writes == []  # on n'attend pas MongoDB une 2e fois


def test_write_failure_keeps_the_answer(services, monkeypatch) -> None:
    monkeypatch.setattr(nodes, "write_cache", down)
    assert run()["answer"] == "Texte du LLM"