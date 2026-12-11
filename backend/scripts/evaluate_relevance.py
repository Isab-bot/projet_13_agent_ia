"""Test de pertinence de la recherche vectorielle (sous-étape 3.9b).

Pose des questions dont on connaît la bonne réponse (code ECO attendu) au VRAI
service (Qwen3 + Milvus), et note le rang et le score de la bonne fiche.
Demande du mentor (07/12) : tester la pertinence pour différentes ouvertures.

Lancement (depuis backend/, Milvus démarré, collection importée) :
    uv run python -m scripts.evaluate_relevance
"""

from collections import defaultdict

from app.services.vector_search import search_openings

# (type de question, question, ECO attendu ; None = hors sujet, aucune bonne réponse)
QUESTIONS = [
    ("1. nom français", "Partie italienne", "C50"),
    ("1. nom français", "Défense sicilienne", "B20"),
    ("1. nom français", "Gambit dame", "D06"),
    ("2. nom anglais", "Ruy Lopez", "C60"),
    ("2. nom anglais", "Caro-Kann Defense", "B10"),
    ("2. nom anglais", "King's Indian Defense", "E60"),
    ("3. sans accent", "defense francaise", "C00"),
    ("3. sans accent", "partie anglaise", "A10"),
    ("4. coups", "1.e4 c5", "B20"),
    ("4. coups", "1.d4 d5 2.c4", "D06"),
    ("4. coups", "1.e4 e5 2.Nf3 Nc6 3.Bb5", "C60"),
    ("4. coups", "1.c4", "A10"),
    ("5. code ECO", "C00", "C00"),
    ("5. code ECO", "E60", "E60"),
    ("6. description", "Les Noirs répondent c6 au premier coup e4", "B10"),
    ("6. description", "Les Blancs offrent un pion de l'aile dame au 2e coup", "D06"),
    ("6. description", "Le fou blanc attaque le cavalier en b5", "C60"),
    ("7. hors sujet", "Recette des crêpes", None),
    ("7. hors sujet", "Partie de tennis", None),
]


def rank_of(expected_eco: str, ecos: list[str]) -> int | None:
    """Position (1, 2, 3) de la bonne fiche dans les résultats, ou None si absente."""
    return ecos.index(expected_eco) + 1 if expected_eco in ecos else None


def main() -> None:
    by_type = defaultdict(lambda: {"total": 0, "top1": 0, "top3": 0})
    print(f"{'type':<16} | {'question':<52} | attendu | rang | score | 1re fiche trouvée")
    for question_type, question, expected in QUESTIONS:
        result = search_openings(question)  # 3 fiches par défaut
        ecos = [doc.eco for doc in result.results]
        first = result.results[0]

        if expected is None:  # hors sujet : on regarde seulement le meilleur score
            print(
                f"{question_type:<16} | {question:<52} | {'-':<7} | {'-':>4} | "
                f"{first.score:.3f} | {first.name}"
            )
            continue

        rank = rank_of(expected, ecos)
        score = result.results[rank - 1].score if rank else None
        stats = by_type[question_type]
        stats["total"] += 1
        stats["top1"] += rank == 1
        stats["top3"] += rank is not None
        print(
            f"{question_type:<16} | {question:<52} | {expected:<7} | "
            f"{rank if rank else 'absent':>4} | "
            f"{f'{score:.3f}' if score else '  -  '} | {first.name}"
        )

    print("\nBilan par type de question (bonne fiche en 1re position / dans les 3)")
    total = {"total": 0, "top1": 0, "top3": 0}
    for question_type, stats in by_type.items():
        print(
            f"  {question_type:<16} : {stats['top1']}/{stats['total']} en 1re, "
            f"{stats['top3']}/{stats['total']} dans les 3"
        )
        for key in total:
            total[key] += stats[key]
    print(
        f"  {'TOTAL':<16} : {total['top1']}/{total['total']} en 1re, "
        f"{total['top3']}/{total['total']} dans les 3"
    )


if __name__ == "__main__":
    main()