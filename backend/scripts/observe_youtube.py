"""Observation : un seul appel réel à YouTube, pour voir ce que renvoie la recherche.

But : décider des filtres et des métadonnées du service AVANT de l'écrire (sous-étape 4.2).
Lancement (depuis backend/) : uv run python -m scripts.observe_youtube
Coût : 1 recherche (search.list) sur le quota du jour.

Même idée que scripts/measure_depth.py : observer avant de décider.
"""

import json

from googleapiclient.discovery import build

from app.config import YOUTUBE_API_KEY

# Nom d'ouverture tel que Lichess le renvoie (en anglais) + mots-clés de la consigne
QUERY = "Sicilian Defense chess opening tutorial"
# On en demande 5 pour juger la pertinence ; le service n'en gardera que 3
MAX_RESULTS = 5


def main() -> None:
    if not YOUTUBE_API_KEY:
        print("YOUTUBE_API_KEY est vide : vérifie le fichier .env à la racine du projet.")
        return

    youtube = build("youtube", "v3", developerKey=YOUTUBE_API_KEY)
    response = (
        youtube.search()
        .list(part="snippet", q=QUERY, type="video", maxResults=MAX_RESULTS)
        .execute()
    )

    items = response.get("items", [])
    print(f"Requête : {QUERY!r} | résultats reçus : {len(items)}\n")

    # 1) La réponse brute du premier résultat : tous les champs disponibles
    if items:
        print("=== Premier résultat, réponse brute ===")
        print(json.dumps(items[0], indent=2, ensure_ascii=False))

    # 2) Vue d'ensemble : de quoi juger la pertinence
    print("\n=== Les résultats, en résumé ===")
    for rank, item in enumerate(items, start=1):
        snippet = item["snippet"]
        video_id = item["id"]["videoId"]
        print(f"{rank}. {snippet['title']}")
        print(f"   Chaîne : {snippet['channelTitle']} | Date : {snippet['publishedAt'][:10]}")
        print(f"   Lien   : https://www.youtube.com/watch?v={video_id}\n")


if __name__ == "__main__":
    main()
    