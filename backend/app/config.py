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

# --- CORS : pages web autorisées à lire les réponses de l'API (étape 7) -----

# Une origine = protocole + hôte + port ; par défaut, l'interface Angular en développement
CORS_ORIGINS = os.getenv("CORS_ORIGINS", "http://localhost:4200").split(",")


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

# --- YouTube (vidéos explicatives, étape 4) ---------------------------------

# Clé YouTube Data API v3 ; valeur réelle dans .env (jamais dans Git)
YOUTUBE_API_KEY = os.getenv("YOUTUBE_API_KEY", "")
# Mots-clés ajoutés au nom de l'ouverture (consigne : "chess opening", "tutorial")
YOUTUBE_KEYWORDS = "chess opening tutorial"
# Langue des résultats : les noms d'ouverture de Lichess sont en anglais (décision 4.2)
YOUTUBE_LANGUAGE = "en"
# Vidéos renvoyées : 3 au maximum (bilan de mentorat du 07/12)
YOUTUBE_MAX_VIDEOS = 3
# Résultats demandés à YouTube pour en garder 3 de chaînes différentes : 5 ont suffi
# pour les 8 ouvertures du corpus (scripts/measure_youtube_relevance.py) ; même coût
YOUTUBE_SEARCH_POOL = 5
# Un utilisateur attend la réponse : on abandonne vite (comme Lichess)
YOUTUBE_TIMEOUT_S = 5.0

# Vidéos générales (bilan de mentorat du 15/12 : toujours 3 vidéos affichées)
# Requête quand aucune ouverture n'est identifiée, ou pour compléter jusqu'à 3
YOUTUBE_GENERAL_QUERY = "chess opening principles for beginners"
# Réserve de vidéos générales : 10 résultats pour le prix d'une recherche, 3 tirées au hasard
YOUTUBE_GENERAL_POOL = 10
# Réserve gardée en mémoire 24 h : environ 1 recherche générale par jour (quota)
YOUTUBE_GENERAL_CACHE_S = 24 * 60 * 60


# --- LLM : rédaction de la réponse finale (étape 5) -------------------------

# Modèle servi par Ollama, choisi pour l'ancrage (décision 5.1) ; repli possible : "mistral"
OLLAMA_MODEL = "llama3.1:8b"
# Adresse du serveur d'inférence Ollama : localhost sur Windows (comme MILVUS_URI)
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
# Route /status : délai pour savoir si Ollama est démarré (il répond aussitôt)
OLLAMA_STATUS_TIMEOUT_S = 2.0


# --- MongoDB : cache des réponses de l'agent (étape 6) ----------------------

# Adresse de MongoDB : localhost sur Windows, mongodb (nom de service) dans Docker
MONGODB_URI = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
# Un utilisateur attend la réponse : si MongoDB ne répond pas, on abandonne vite
# (sans ce réglage, la bibliothèque attend 30 s)
MONGODB_TIMEOUT_MS = 2000
# Base et collection du cache : un document par position
MONGODB_DATABASE = "chess_agent"
MONGODB_COLLECTION = "agent_responses"
# Durée de vie d'une réponse en cache (TTL) : 7 jours (décision du 22/12).
# Pour la changer : supprimer d'abord la collection, car MongoDB refuse de créer
# le même index avec une autre durée
CACHE_TTL_S = 7 * 24 * 60 * 60