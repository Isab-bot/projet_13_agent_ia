"""Observation : écrire et lire le cache MongoDB, avec une fausse réponse de l'agent.

But : voir un cache miss, une écriture, puis un cache hit avec un autre ordre de coups.
Lancement (depuis backend/) : uv run python -m scripts.observe_cache
Prérequis : MongoDB démarré (docker compose up -d mongodb). Aucun appel au LLM ni à YouTube.
"""

from app.services.cache import cache_key, get_collection, read_cache, write_cache
from app.services.fen_validator import validate_fen

# La même position, atteinte par deux ordres de coups : seul le 5e champ change
FEN_1 = (
    "r1bqkbnr/pppp1ppp/2n5/4p3/4P3/5N2/PPPP1PPP/RNBQKB1R w KQkq - 2 3"  # e4 e5 Cf3 Cc6
)
FEN_2 = (
    "r1bqkbnr/pppp1ppp/2n5/4p3/4P3/5N2/PPPP1PPP/RNBQKB1R w KQkq - 0 3"  # Cf3 Cc6 e4 e5
)


def main() -> None:
    key_1 = cache_key(validate_fen(FEN_1))
    key_2 = cache_key(validate_fen(FEN_2))
    print(f"Clé 1 : {key_1}")
    print(f"Clé 2 : {key_2}")

    print(f"\n1. Lecture FEN 1 : {read_cache(key_1)}")
    write_cache(key_1, {"answer": "Texte du LLM (exemple)"})
    print("2. Écriture FEN 1")
    print(f"3. Lecture FEN 1 : {read_cache(key_1)}")
    print(f"4. Lecture FEN 2 : {read_cache(key_2)}")

    index = get_collection().index_information()["created_at_1"]
    print(f"\nIndex TTL : {index['expireAfterSeconds']} secondes")

    # Efface la fausse réponse : elle ne doit pas rester dans le vrai cache
    get_collection().delete_one({"_id": key_1})
    print("Fausse réponse effacée")


if __name__ == "__main__":
    main()