"""Configuration centralisée de l'API.

Les constantes sont regroupées ici pour éviter les valeurs dispersées
dans le code.
"""

import os
from pathlib import Path

from dotenv import load_dotenv

# Lit le .env du projet s'il existe (en local) ; sans effet s'il est absent (Docker, tests)
load_dotenv()

API_TITLE = "Chess Agent API"
API_DESCRIPTION = (
    "API de l'agent IA d'aide à l'apprentissage des ouvertures d'échecs "
    "(Projet 13 - OpenClassrooms AI Engineer)."
)
API_VERSION = "0.1.0"

# Préfixe commun à toutes les routes : permet de versionner l'API
API_PREFIX = "/api/v1"


# --- Lichess (explorateur d'ouvertures, base des parties de maîtres) -------

LICHESS_EXPLORER_URL = "https://explorer.lichess.ovh/masters"
# Un utilisateur attend la réponse : on abandonne vite 
LICHESS_TIMEOUT_S = 5.0
# Jeton personnel exigé par l'explorateur ; valeur réelle dans .env (jamais dans Git)
LICHESS_TOKEN = os.getenv("LICHESS_TOKEN", "")


# --- Stockfish (moteur d'analyse, installé hors du projet) ------------------

# Chemin du programme ; valeur réelle dans .env (elle diffère entre Windows et Docker)
STOCKFISH_PATH = os.getenv("STOCKFISH_PATH", "stockfish")
# Profondeur de calcul : 18 demi-coups (~0,8 s), choisie après mesure (scripts/measure_depth.py) :
# évaluations plus proches de la profondeur 20 qu'à 15, en restant sous la seconde
STOCKFISH_DEPTH = 18
# Nombre de meilleurs coups renvoyés (option MultiPV) : 3
STOCKFISH_MULTIPV = 3


# --- Agrégation Lichess + Stockfish (sous-étape 2.8) ------------------------

# Nombre de recommandations gardées par source 
AGGREGATE_TOP_N = 3



# --- RAG : corpus WikiChess, embeddings, Milvus (étape 3) --------------------

# Dossier backend/ (deux niveaux au-dessus de ce fichier : app/config.py)
BACKEND_DIR = Path(__file__).resolve().parent.parent
# Corpus relevé à la main  ; exclu du dépôt par le .gitignore
CORPUS_PATH = BACKEND_DIR / "data" / "wikichess_openings.jsonl"

# Adresse du bibliothécaire : localhost sur Windows (.env), standalone dans Docker
MILVUS_URI = os.getenv("MILVUS_URI", "http://localhost:19530")
MILVUS_COLLECTION = "wikichess_openings"

# Modèle d'embedding local, multilingue  ; dimension par défaut
EMBEDDING_MODEL = "Qwen/Qwen3-Embedding-0.6B"
EMBEDDING_DIM = 1024

# Format du modèle : float32, 4 fois plus rapide que bfloat16 sur CPU, même vecteur
# (similarité 0.9998, mesuré avec scripts/measure_embedding.py)
EMBEDDING_DTYPE = "float32"


# Recherche vectorielle : nombre de fiches renvoyées, délai max de connexion à Milvus
VECTOR_SEARCH_TOP_K = 3
MILVUS_TIMEOUT_S = 5

# Maximum demandable par le client : le corpus compte 8 fiches
VECTOR_SEARCH_MAX_K = 8