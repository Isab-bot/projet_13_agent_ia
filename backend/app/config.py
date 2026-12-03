"""Configuration centralisée de l'API.

Les constantes sont regroupées ici pour éviter les valeurs dispersées
dans le code.
"""

import os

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
# Un utilisateur attend la réponse : on abandonne vite (P12 : 30 s en tâche de fond)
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