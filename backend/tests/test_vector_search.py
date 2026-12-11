"""Tests du service de recherche vectorielle (sous-étape 3.7), sans Milvus ni modèle.

Un faux Milvus et un faux modèle remplacent les vrais : chaque test choisit
la réponse simulée, comme le faux Lichess de test_lichess.py.
"""

import pytest
from pymilvus.exceptions import MilvusException

from app.services.vector_search import VectorSearchUnavailableError, search_openings

# Forme d'une vraie réponse de MilvusClient.search pour une question
HITS = [
    {
        "id": 1,
        "distance": 0.50401234,
        "entity": {
            "name": "Partie italienne (Italian Game)",
            "eco": "C50",
            "moves": "1.e4 e5 2.Nf3 Nc6 3.Bc4",
            "source_url": "https://ficgs.com/wikichess_45.html",
        },
    },
    {
        "id": 2,
        "distance": 0.33981,
        "entity": {
            "name": "Partie anglaise (English Opening)",
            "eco": "A10",
            "moves": "1.c4",
            "source_url": "https://ficgs.com/wikichess_29.html",
        },
    },
]


class FakeModel:
    """Faux cartographe : note les appels, renvoie un petit vecteur."""

    def __init__(self) -> None:
        self.calls = []

    def encode(self, text, prompt_name=None):
        self.calls.append((text, prompt_name))
        return [0.1, 0.2, 0.3]


class FakeMilvus:
    """Faux bibliothécaire : renvoie `hits` ou lève `error`, note les recherches."""

    def __init__(self, hits=None, error=None) -> None:
        self.hits = hits
        self.error = error
        self.calls = []

    def search(self, collection, data, limit, output_fields):
        self.calls.append({"collection": collection, "data": data, "limit": limit})
        if self.error:
            raise self.error
        return [self.hits]  # une liste de résultats par question envoyée


def test_hits_become_opening_documents() -> None:
    result = search_openings(
        "Partie italienne", client=FakeMilvus(hits=HITS), model=FakeModel()
    )

    assert result.query == "Partie italienne"
    assert [doc.eco for doc in result.results] == ["C50", "A10"]
    assert result.results[0].score == 0.504  # arrondi à 4 décimales
    assert result.results[0].source_url == "https://ficgs.com/wikichess_45.html"


def test_query_prompt_and_top_k_are_used() -> None:
    model = FakeModel()
    milvus = FakeMilvus(hits=HITS)

    search_openings("Partie italienne", top_k=2, client=milvus, model=model)

    # Erreur silencieuse évitée : la question doit être encodée comme une question
    assert model.calls == [("Partie italienne", "query")]
    assert milvus.calls[0]["limit"] == 2
    assert milvus.calls[0]["data"] == [[0.1, 0.2, 0.3]]


def test_milvus_error_raises_vector_search_unavailable() -> None:
    milvus = FakeMilvus(error=MilvusException(message="collection does not exist"))

    with pytest.raises(VectorSearchUnavailableError):
        search_openings("Partie italienne", client=milvus, model=FakeModel())


def test_unexpected_response_raises_vector_search_unavailable() -> None:
    broken_hits = [{"id": 1, "distance": 0.5, "entity": {"name": "Sans ECO"}}]

    with pytest.raises(VectorSearchUnavailableError):
        search_openings(
            "Partie italienne", client=FakeMilvus(hits=broken_hits), model=FakeModel()
        )