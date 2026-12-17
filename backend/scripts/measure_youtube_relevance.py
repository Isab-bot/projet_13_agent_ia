"""Mesure : fréquence du bruit dans les résultats YouTube, sur les 8 ouvertures du corpus.

But : décider s'il faut un filtre sur les titres (ex. « Anti- ») avant d'écrire le service
(sous-étape 4.2). Même idée que scripts/evaluate_relevance.py à l'étape 3.
Lancement (depuis backend/) : uv run python -m scripts.measure_youtube_relevance
Coût : 8 recherches (search.list), environ 8 % du quota du jour.
"""

import html

from googleapiclient.discovery import build

from app.config import YOUTUBE_API_KEY

# Les 8 ouvertures du corpus, avec le nom anglais que renvoie Lichess (opening.name)
OPENINGS = [
    "Italian Game",
    "Ruy Lopez",
    "Sicilian Defense",
    "French Defense",
    "Caro-Kann Defense",
    "Queen's Gambit",
    "King's Indian Defense",
    "English Opening",
]
# Mots-clés de la consigne, ajoutés au nom de l'ouverture
KEYWORDS = "chess opening tutorial"
# 5 résultats pour juger ; le service n'en gardera que 3 (marqués *)
MAX_RESULTS = 5
KEPT = 3


def main() -> None:
    if not YOUTUBE_API_KEY:
        print("YOUTUBE_API_KEY est vide : vérifie le fichier .env à la racine du projet.")
        return

    youtube = build("youtube", "v3", developerKey=YOUTUBE_API_KEY)

    for opening in OPENINGS:
        query = f"{opening} {KEYWORDS}"
        response = (
            youtube.search()
            .list(
                part="snippet",
                q=query,
                type="video",
                maxResults=MAX_RESULTS,
                videoEmbeddable="true",  # décision 4.2 : lecture intégrée possible
                relevanceLanguage="en",  # décision 4.2 : noms Lichess en anglais
            )
            .execute()
        )
        items = response.get("items", [])
        print(f"=== {opening} | résultats reçus : {len(items)} ===")
        for rank, item in enumerate(items, start=1):
            mark = "*" if rank <= KEPT else " "
            title = html.unescape(item["snippet"]["title"])  # &#39; -> '
            channel = item["snippet"]["channelTitle"]
            print(f"{mark}{rank}. {title}  [{channel}]")
        print()


if __name__ == "__main__":
    main()