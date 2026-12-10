"""Mesure : temps d'encodage d'une question selon le format du modèle.

But : décider du format de Qwen3 pour la recherche (sous-étape 3.7), après
l'avertissement « loaded in torch.bfloat16 on CPU » du script d'import.
Lancement (depuis backend/) : uv run python -m scripts.measure_embedding

Même idée que scripts/measure_depth.py (étape 2) : mesurer avant de décider.
"""

import time

import numpy as np
import torch
from sentence_transformers import SentenceTransformer

from app.config import EMBEDDING_MODEL

# Questions types qu'un utilisateur ou l'agent pourrait poser
QUESTIONS = [
    "Partie italienne",
    "Sicilian Defense",
    "Quelle ouverture commence par 1.e4 c5 ?",
    "Ouverture où le fou blanc va en b5",
]

# Nombre de répétitions par question (le 1er encodage est souvent plus lent)
REPEATS = 5

FORMATS = {
    "bfloat16 (défaut)": {},
    "float32": {"dtype": torch.float32},
}


def main() -> None:
    vectors = {}
    print(f"Modèle : {EMBEDDING_MODEL}\n")
    print("format            | chargement (s) | 1re question (s) | moyenne ensuite (s)")
    for label, model_kwargs in FORMATS.items():
        start = time.perf_counter()
        model = SentenceTransformer(EMBEDDING_MODEL, model_kwargs=model_kwargs)
        load_time = time.perf_counter() - start

        start = time.perf_counter()
        model.encode(QUESTIONS[0], prompt_name="query")
        first_time = time.perf_counter() - start

        times = []
        for question in QUESTIONS:
            for _ in range(REPEATS):
                start = time.perf_counter()
                model.encode(question, prompt_name="query")
                times.append(time.perf_counter() - start)
        mean_time = sum(times) / len(times)

        vectors[label] = model.encode(QUESTIONS, prompt_name="query")
        print(
            f"{label:<17} | {load_time:>14.2f} | {first_time:>16.3f} | {mean_time:>19.3f}"
        )

    # Les deux formats donnent-ils presque le même vecteur ? (1.0 = identiques)
    first, second = (np.asarray(v, dtype=np.float32) for v in vectors.values())
    similarities = (first * second).sum(axis=1) / (
        np.linalg.norm(first, axis=1) * np.linalg.norm(second, axis=1)
    )
    print(f"\nSimilarité cosinus bfloat16 / float32 : min {similarities.min():.4f}")


if __name__ == "__main__":
    main()