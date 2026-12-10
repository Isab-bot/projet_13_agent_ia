"""Service de recherche vectorielle : fiches d'ouvertures les plus proches d'une question.

Entrée : une question en texte libre (nom d'ouverture, coups, description).
Sortie : VectorSearchResult, les VECTOR_SEARCH_TOP_K fiches les plus proches avec leur score.
Erreur : VectorSearchUnavailableError (Milvus injoignable, collection absente),
         traduite en 503 par app/exceptions.py.

Même rôle que le retriever du Projet 7 (FAISS dans un fichier) ;
ici la base est un serveur Milvus, interrogé par le réseau.
"""

import logging
from functools import lru_cache

from pymilvus import MilvusClient
from pymilvus.exceptions import MilvusException

from app.config import (
    EMBEDDING_DTYPE,
    EMBEDDING_MODEL,
    MILVUS_COLLECTION,
    MILVUS_TIMEOUT_S,
    MILVUS_URI,
    VECTOR_SEARCH_TOP_K,
)
from app.schemas import OpeningDocument, VectorSearchResult

logger = logging.getLogger(__name__)

# Métadonnées renvoyées pour chaque fiche trouvée (ce qui sert à MONTRER)
OUTPUT_FIELDS = ["name", "eco", "moves", "source_url"]


class VectorSearchUnavailableError(Exception):
    """La base vectorielle Milvus n'a pas fourni de réponse exploitable."""


@lru_cache(maxsize=1)
def get_embedding_model():
    """Charge Qwen3 une seule fois (~3 s), puis le garde en mémoire.

    Utilisé aussi par scripts/build_index.py : même modèle, même format
    à l'import et à la recherche.
    """
    # Import ici : PyTorch met plusieurs secondes à se charger, inutile pour les tests
    from sentence_transformers import SentenceTransformer

    logger.info("Chargement du modèle %s (%s)", EMBEDDING_MODEL, EMBEDDING_DTYPE)
    return SentenceTransformer(EMBEDDING_MODEL, model_kwargs={"dtype": EMBEDDING_DTYPE})


def _search(client: MilvusClient, vector: list[float], top_k: int) -> list[dict]:
    """Demande à Milvus les fiches les plus proches, ou lève VectorSearchUnavailableError."""
    try:
        results = client.search(
            MILVUS_COLLECTION, data=[vector], limit=top_k, output_fields=OUTPUT_FIELDS
        )
        return results[0]  # une seule question envoyée -> une seule liste de résultats
    except MilvusException as error:
        logger.error("Milvus : recherche impossible : %s", error)
        raise VectorSearchUnavailableError(
            "Recherche impossible : Milvus ou la collection est indisponible"
        ) from error


def search_openings(
    query: str,
    top_k: int = VECTOR_SEARCH_TOP_K,
    client: MilvusClient | None = None,
    model=None,
) -> VectorSearchResult:
    """Fiches d'ouvertures les plus proches de la question, de la plus proche à la moins proche.

    `client` et `model` permettent aux tests d'injecter un faux Milvus et un faux modèle.
    """
    if model is None:
        model = get_embedding_model()
    # Les questions sont encodées avec le prompt "query" (documents : sans prompt)
    vector = [float(x) for x in model.encode(query, prompt_name="query")]

    if client is None:
        try:
            own_client = MilvusClient(uri=MILVUS_URI, timeout=MILVUS_TIMEOUT_S)
        except MilvusException as error:
            logger.error("Milvus : connexion impossible à %s : %s", MILVUS_URI, error)
            raise VectorSearchUnavailableError("Milvus est injoignable") from error
        try:
            hits = _search(own_client, vector, top_k)
        finally:
            own_client.close()  # on referme la connexion qu'on a ouverte
    else:
        hits = _search(client, vector, top_k)

    try:
        documents = [
            OpeningDocument(
                name=hit["entity"]["name"],
                eco=hit["entity"]["eco"],
                moves=hit["entity"]["moves"],
                source_url=hit["entity"]["source_url"],
                # Avec COSINE, la « distance » est une similarité : plus grand = plus proche
                score=round(hit["distance"], 4),
            )
            for hit in hits
        ]
    except (KeyError, TypeError) as error:
        logger.error("Milvus : structure de réponse inattendue : %s", error)
        raise VectorSearchUnavailableError("Réponse de Milvus inattendue") from error
    return VectorSearchResult(query=query, results=documents)