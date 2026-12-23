"""Tests du service de cache (étape 6), avec une fausse collection MongoDB."""

from datetime import UTC, datetime

import chess
import pytest
from pymongo.errors import ServerSelectionTimeoutError

from app.services.cache import CacheUnavailableError, cache_key, read_cache, write_cache

REPONSE = {"opening": None, "moves": [], "documents": [], "answer": "Texte"}


class FakeCollection:
    """Fausse collection : garde les documents dans un dictionnaire, par `_id`."""

    def __init__(self):
        self.documents = {}

    def find_one(self, query: dict) -> dict | None:
        return self.documents.get(query["_id"])

    def replace_one(self, query: dict, document: dict, upsert: bool) -> None:
        assert upsert  # sans upsert, une nouvelle clé ne serait jamais écrite
        self.documents[query["_id"]] = document


class DownCollection:
    """MongoDB arrêté : chaque opération échoue."""

    def find_one(self, query):
        raise ServerSelectionTimeoutError("panne")

    def replace_one(self, query, document, upsert):
        raise ServerSelectionTimeoutError("panne")


def board_after(*moves: str) -> chess.Board:
    board = chess.Board()
    for move in moves:
        board.push_san(move)
    return board


# --- Clé --------------------------------------------------------------------


def test_same_position_by_two_move_orders_gives_same_key() -> None:
    board_1 = board_after("e4", "e5", "Nf3", "Nc6")
    board_2 = board_after("Nf3", "Nc6", "e4", "e5")
    assert board_1.fen() != board_2.fen()  # les compteurs diffèrent
    assert cache_key(board_1) == cache_key(board_2)


def test_side_to_move_changes_the_key() -> None:
    white = chess.Board("4k3/8/8/8/8/8/8/4K2R w - - 0 1")
    black = chess.Board("4k3/8/8/8/8/8/8/4K2R b - - 0 1")
    assert cache_key(white) != cache_key(black)


# --- Lecture et écriture ----------------------------------------------------


def test_missing_key_is_a_miss() -> None:
    assert read_cache("absente", FakeCollection()) is None


def test_written_response_is_a_hit() -> None:
    collection = FakeCollection()
    write_cache("cle", REPONSE, collection)
    assert read_cache("cle", collection) == REPONSE


def test_document_has_a_creation_date_for_the_ttl() -> None:
    collection = FakeCollection()
    write_cache("cle", REPONSE, collection)
    created_at = collection.documents["cle"]["created_at"]
    assert (datetime.now(UTC) - created_at).total_seconds() < 5


def test_second_write_replaces_the_first() -> None:
    collection = FakeCollection()
    write_cache("cle", REPONSE, collection)
    write_cache("cle", {**REPONSE, "answer": "Nouveau"}, collection)
    assert len(collection.documents) == 1
    assert read_cache("cle", collection)["answer"] == "Nouveau"


# --- Panne de MongoDB -------------------------------------------------------


def test_read_failure_raises_cache_unavailable() -> None:
    with pytest.raises(CacheUnavailableError):
        read_cache("cle", DownCollection())


def test_write_failure_raises_cache_unavailable() -> None:
    with pytest.raises(CacheUnavailableError):
        write_cache("cle", REPONSE, DownCollection())