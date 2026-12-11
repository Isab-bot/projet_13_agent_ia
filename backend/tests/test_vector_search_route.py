"""Tests de la route GET /api/v1/vector-search (sous-étape 3.8), sans Milvus ni modèle.

monkeypatch remplace le service de recherche par un acteur pendant le test.
"""

import pytest
from fastapi.testclient import TestClient

import app.main
from app.schemas import OpeningDocument, VectorSearchResult
from app.services.vector_search import VectorSearchUnavailableError

ROUTE = "/api/v1/vector-search"

ITALIAN = OpeningDocument(
    name="Partie italienne (Italian Game)",
    eco="C50",
    moves="1.e4 e5 2.Nf3 Nc6 3.Bc4",
    source_url="https://ficgs.com/wikichess_45.html",
    score=0.504,
)


@pytest.fixture
def client() -> TestClient:
    return TestClient(app.main.app)


@pytest.fixture
def calls(monkeypatch) -> list:
    """Remplace le service par un acteur qui note chaque appel (question, top_k)."""
    recorded = []

    def fake_search(query, top_k=3):
        recorded.append((query, top_k))
        return VectorSearchResult(query=query, results=[ITALIAN])

    monkeypatch.setattr(app.main, "search_openings", fake_search)
    return recorded


def test_valid_query_returns_200_with_default_top_k(client, calls) -> None:
    response = client.get(ROUTE, params={"query": "Partie italienne"})

    assert response.status_code == 200
    assert response.json()["results"][0]["eco"] == "C50"
    assert calls == [("Partie italienne", 3)]  # top_k absent -> 3 par défaut


def test_top_k_is_passed_to_service(client, calls) -> None:
    response = client.get(ROUTE, params={"query": "Partie italienne", "top_k": 1})

    assert response.status_code == 200
    assert calls == [("Partie italienne", 1)]


def test_too_short_query_returns_422_without_calling_service(client, calls) -> None:
    response = client.get(ROUTE, params={"query": "x"})

    assert response.status_code == 422
    assert calls == []  # le guichet a refusé avant le service


@pytest.mark.parametrize("top_k", [0, 9])
def test_top_k_out_of_range_returns_422_without_calling_service(
    client, calls, top_k
) -> None:
    response = client.get(ROUTE, params={"query": "Partie italienne", "top_k": top_k})

    assert response.status_code == 422
    assert calls == []


def test_milvus_down_returns_503(client, monkeypatch) -> None:
    def milvus_down(query, top_k=3):
        raise VectorSearchUnavailableError("Milvus est injoignable")

    monkeypatch.setattr(app.main, "search_openings", milvus_down)

    response = client.get(ROUTE, params={"query": "Partie italienne"})

    assert response.status_code == 503
    assert response.json()["detail"] == "Milvus est injoignable"