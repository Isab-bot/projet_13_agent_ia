"""Import du corpus WikiChess dans Milvus (sous-étape 3.6, livrable 1 de l'étape 3).

Étapes : lire le JSONL -> construire le texte de chaque fiche -> le vectoriser
avec Qwen3-Embedding-0.6B -> recréer la collection -> insérer les fiches.

Lancement (depuis backend/, Milvus démarré) : uv run python -m scripts.build_index

Même idée que scripts/rebuild_index.py du Projet 7 : le JSONL est la source
de vérité, Milvus en est une copie qu'on reconstruit entièrement à chaque import
(adapté à un petit corpus ; pour un gros corpus : identifiant stable + upsert).
"""

import json
from pathlib import Path

from pymilvus import DataType, MilvusClient

from app.config import (
    CORPUS_PATH,
    EMBEDDING_DIM,
    EMBEDDING_MODEL,
    MILVUS_COLLECTION,
    MILVUS_URI,
)

# Les 5 champs relevés à la main sur WikiChess (sous-étape 3.2)
REQUIRED_FIELDS = ("name", "opening", "eco", "moves", "source_url")

# Longueur maximale des champs texte dans Milvus (VARCHAR)
MAX_TEXT_LENGTH = 1024


def load_corpus(path: Path) -> list[dict]:
    """Lit le fichier JSONL : une fiche par ligne, 5 champs obligatoires."""
    entries = []
    with path.open(encoding="utf-8") as f:
        for line_number, line in enumerate(f, start=1):
            if not line.strip():
                continue  # ligne vide ignorée
            entry = json.loads(line)
            missing = [field for field in REQUIRED_FIELDS if not entry.get(field)]
            if missing:
                raise ValueError(
                    f"Ligne {line_number} : champ(s) manquant(s) {missing}"
                )
            entries.append(entry)
    return entries


def build_text(entry: dict) -> str:
    """Phrase vectorisée : ce qui sert à TROUVER la fiche (décision 3.5a)."""
    return f"{entry['name']}. {entry['opening']}. ECO {entry['eco']}. Coups : {entry['moves']}"


def recreate_collection(client: MilvusClient) -> None:
    """Supprime la collection si elle existe, puis la recrée vide (FLAT + COSINE)."""
    if client.has_collection(MILVUS_COLLECTION):
        client.drop_collection(MILVUS_COLLECTION)

    # Le formulaire de chaque fiche : 1 clé, 1 vecteur, 5 champs texte
    schema = client.create_schema(auto_id=True)
    schema.add_field("id", DataType.INT64, is_primary=True)
    schema.add_field("vector", DataType.FLOAT_VECTOR, dim=EMBEDDING_DIM)
    schema.add_field("text", DataType.VARCHAR, max_length=MAX_TEXT_LENGTH)
    schema.add_field("name", DataType.VARCHAR, max_length=MAX_TEXT_LENGTH)
    schema.add_field("eco", DataType.VARCHAR, max_length=8)
    schema.add_field("moves", DataType.VARCHAR, max_length=MAX_TEXT_LENGTH)
    schema.add_field("source_url", DataType.VARCHAR, max_length=MAX_TEXT_LENGTH)

    # Feuilleter tout le classeur (FLAT, exact) et mesurer l'angle (COSINE)
    index_params = client.prepare_index_params()
    index_params.add_index(field_name="vector", index_type="FLAT", metric_type="COSINE")

    client.create_collection(
        MILVUS_COLLECTION, schema=schema, index_params=index_params
    )


def build_rows(entries: list[dict], model) -> list[dict]:
    """Vectorise les textes (documents : sans prompt) et prépare les lignes à insérer."""
    texts = [build_text(entry) for entry in entries]
    vectors = model.encode(texts)
    return [
        {
            "vector": [float(x) for x in vector],
            "text": text,
            "name": entry["name"],
            "eco": entry["eco"],
            "moves": entry["moves"],
            "source_url": entry["source_url"],
        }
        for entry, text, vector in zip(entries, texts, vectors, strict=True)
    ]


def main() -> None:
    # Import ici : le chargement de PyTorch est long, inutile pour les tests
    from sentence_transformers import SentenceTransformer

    entries = load_corpus(CORPUS_PATH)
    print(f"Corpus : {len(entries)} fiches lues dans {CORPUS_PATH}")

    print(f"Modèle : {EMBEDDING_MODEL} (premier lancement = téléchargement)")
    model = SentenceTransformer(EMBEDDING_MODEL)
    rows = build_rows(entries, model)

    client = MilvusClient(uri=MILVUS_URI)
    recreate_collection(client)
    client.insert(MILVUS_COLLECTION, rows)
    client.flush(MILVUS_COLLECTION)  # écrit les fiches pour que le compte soit à jour

    count = client.get_collection_stats(MILVUS_COLLECTION)["row_count"]
    print(f"Milvus ({MILVUS_URI}) : collection '{MILVUS_COLLECTION}', {count} fiches")


if __name__ == "__main__":
    main()