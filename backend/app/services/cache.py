"""Service de cache : réponses de l'agent enregistrées dans MongoDB, une par position.

Entrée : une position (Board) pour la clé, une réponse (dict) à enregistrer.
Sortie : la réponse enregistrée (cache hit), ou None (cache miss).
Erreur : CacheUnavailableError (MongoDB injoignable) ; l'appelant décide du repli.
"""

import logging
from datetime import UTC, datetime
from functools import lru_cache

import chess
from pymongo import MongoClient
from pymongo.collection import Collection
from pymongo.errors import PyMongoError

from app.config import (
    CACHE_TTL_S,
    MONGODB_COLLECTION,
    MONGODB_DATABASE,
    MONGODB_TIMEOUT_MS,
    MONGODB_URI,
)

logger = logging.getLogger(__name__)


class CacheUnavailableError(Exception):
    """MongoDB n'a pas répondu : lecture ou écriture du cache impossible."""


def cache_key(board: chess.Board) -> str:
    """Clé exacte d'une position : la FEN sans ses deux compteurs (4 premiers champs).

    La même position, atteinte par un autre ordre de coups, donne la même clé.
    """
    return board.epd()


@lru_cache(maxsize=1)
def get_collection() -> Collection:
    """Se connecte une seule fois, puis garde la collection en mémoire.

    Crée aussi l'index TTL s'il n'existe pas : MongoDB supprime un document
    CACHE_TTL_S secondes après la date de son champ `created_at`.
    """
    client = MongoClient(MONGODB_URI, serverSelectionTimeoutMS=MONGODB_TIMEOUT_MS)
    collection = client[MONGODB_DATABASE][MONGODB_COLLECTION]
    collection.create_index("created_at", expireAfterSeconds=CACHE_TTL_S)
    return collection


def read_cache(key: str, collection: Collection | None = None) -> dict | None:
    """Cherche la clé exacte : renvoie la réponse (hit) ou None (miss).

    `collection` permet aux tests d'injecter une fausse collection.
    """
    try:
        if collection is None:
            collection = get_collection()
        document = collection.find_one({"_id": key})
    except PyMongoError as error:
        logger.warning("Cache : lecture impossible : %s", error)
        raise CacheUnavailableError("MongoDB est injoignable") from error
    if document is None:
        return None
    return document["response"]


def write_cache(key: str, response: dict, collection: Collection | None = None) -> None:
    """Enregistre la réponse sous cette clé ; remplace l'ancienne si elle existe."""
    document = {"_id": key, "created_at": datetime.now(UTC), "response": response}
    try:
        if collection is None:
            collection = get_collection()
        collection.replace_one({"_id": key}, document, upsert=True)
    except PyMongoError as error:
        logger.warning("Cache : écriture impossible : %s", error)
        raise CacheUnavailableError("MongoDB est injoignable") from error