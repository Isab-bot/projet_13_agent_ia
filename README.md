# Projet 13 — Agent IA d'aide à l'apprentissage des échecs

POC d'un agent IA qui accompagne un joueur d'échecs dans l'apprentissage des ouvertures
et l'analyse de positions (formation OpenClassrooms AI Engineer).

## 🎯 Objectif

À partir d'une position (notation FEN), l'agent :
- identifie l'ouverture et les coups théoriques (Lichess) ;
- évalue les coups et analyse la position (Stockfish), et compare les deux sources ;
- enrichit l'explication avec une base documentaire (RAG Wikichess + Milvus) ;
- propose des vidéos pédagogiques (API YouTube) ;
- synthétise une réponse structurée avec un LLM, sans inventer de coups.

## 🏗️ Architecture cible

| Composant | Rôle |
|---|---|
| FastAPI | API backend exposant l'agent |
| LangGraph | Orchestration des outils de l'agent |
| Lichess / Stockfish | Théorie d'ouverture (popularité) / analyse du moteur (qualité) |
| Milvus | Base vectorielle du RAG |
| MongoDB | Cache ou historique des analyses (rôle à préciser) |
| Angular | Interface utilisateur (échiquier + recommandations) |
| Docker Compose | Orchestration des services |

## 📁 Structure du projet

```
projet_13_agent_ia/
├── backend/                    # API FastAPI (projet uv, Python 3.13)
│   ├── app/
│   │   ├── main.py             # routes (guichets)
│   │   ├── config.py           # réglages (Lichess, Stockfish, agrégation)
│   │   ├── schemas.py          # formats de réponse (Pydantic)
│   │   ├── exceptions.py       # erreurs métier -> codes HTTP
│   │   └── services/           # logique métier, une brique par fichier
│   │       ├── fen_validator.py
│   │       ├── lichess.py
│   │       ├── stockfish.py
│   │       └── aggregator.py   # tableau commun Lichess + Stockfish
│   ├── scripts/
│   │   └── measure_depth.py    # mesure du réglage de profondeur Stockfish
│   ├── tests/                  # tests unitaires, sans réseau ni moteur
│   └── Dockerfile              # image de l'API, avec Stockfish 19
├── frontend/                   # Interface Angular (étape 5)
├── docker-compose.yml          # Orchestration des services
├── .env.example                # Modèle des variables d'environnement
└── README.md
```

## 🚀 Démarrage rapide

### Prérequis

- Git
- Docker Desktop (Docker Compose v2)
- [uv](https://docs.astral.sh/uv/) (gestionnaire Python)
- Pour le développement local uniquement : [Stockfish 19](https://stockfishchess.org/download/),
  décompressé hors du projet (dans Docker, l'image l'installe elle-même)
- Un compte [Lichess](https://lichess.org) et un [jeton personnel](https://lichess.org/account/oauth/token/create)
  (aucune permission à cocher), demandé par l'explorateur d'ouvertures

### Installation

```bash
git clone https://github.com/Isab-bot/projet_13_agent_ia.git
cd projet_13_agent_ia
```

### Configuration

```bash
cp .env.example .env
```

| Variable | Rôle | Défaut |
|---|---|---|
| `API_PORT` | Port de la machine hôte pour accéder à l'API | `8000` |
| `LICHESS_TOKEN` | Jeton personnel Lichess (jamais versionné) | vide |
| `STOCKFISH_PATH` | Chemin du programme Stockfish **en local** (ex. `C:/Users/<vous>/Tools/stockfish/stockfish-windows-x86-64-universal.exe`) | `stockfish` |

Dans Docker, `STOCKFISH_PATH` est fixé par le `Dockerfile` (`/usr/local/bin/stockfish`) :
le `.env` n'entre pas dans l'image.

### Environnement de développement (backend)

```bash
cd backend
uv sync --all-groups              # dépendances, outils de dev compris
uv run pytest -v                  # tests (sans réseau ni moteur)
uv run ruff check .               # qualité du code
uv run fastapi dev app/main.py    # API locale sur http://127.0.0.1:8000/docs
uv run python -m scripts.measure_depth   # mesure temps / profondeur Stockfish
```

### Lancement (Docker Compose)

Depuis la racine du projet :

```bash
docker compose up -d --build
docker compose ps        # attendre le statut (healthy)
```

La version de Stockfish est fixée à un seul endroit : `ARG STOCKFISH_TAG=sf_19` dans
`backend/Dockerfile`. Elle doit rester identique à la version locale pour que les
évaluations soient les mêmes partout.

### Arrêt

```bash
docker compose down
```

## 🔌 Routes de l'API

Préfixe commun : `/api/v1`. La FEN se place directement dans l'URL (Swagger encode les espaces).

| Route | Rôle | Réponse |
|---|---|---|
| `GET /healthcheck` | Signe de vie de l'API | `{"status": "ok", ...}` |
| `GET /moves/{fen}` | Coups théoriques (Lichess, parties de maîtres) | Coups, nombre de parties, % de résultats, ouverture |
| `GET /evaluate/{fen}` | Analyse Stockfish (profondeur 18) | 3 meilleurs coups, évaluation en centipawns ou mat, variante |
| `GET /analyze/{fen}` | Tableau commun Lichess + Stockfish | Une ligne par coup, rangs dans chaque source, cases vides si une source ne propose pas le coup |

Documentation interactive : http://localhost:8000/docs

### Codes de réponse

| Code | Cas |
|---|---|
| `200` | Réponse normale. Pour `/analyze`, aussi quand **une seule** source est indisponible (tableau partiel, `lichess_available` ou `stockfish_available` à `false`) |
| `422` | FEN invalide (mal écrite ou position impossible) |
| `503` | Service externe indisponible : Lichess (`/moves`), Stockfish (`/evaluate`), ou les deux (`/analyze`). Inclut le cas où Lichess limite nos requêtes (il répond `429` à l'API) : le client reçoit `503`, car ce n'est pas lui qui a dépassé une limite |
| `500` | Erreur imprévue (le détail reste dans les logs du serveur) |

### Réglages (`backend/app/config.py`)

| Réglage | Valeur | Justification |
|---|---|---|
| `LICHESS_TIMEOUT_S` | 5 s | Un utilisateur attend la réponse |
| `STOCKFISH_DEPTH` | 18 | Mesuré avec `scripts/measure_depth.py` : évaluations plus proches de la profondeur 20 qu'à 15, en moins d'une seconde |
| `STOCKFISH_MULTIPV` / `AGGREGATE_TOP_N` | 3 | 3 recommandations par source (choix validé en mentorat) |

### Limite connue

Le jeton Lichess est lu depuis `.env` en local, mais n'est pas encore transmis au conteneur
Docker. L'explorateur `/masters` répond actuellement sans jeton ; à transmettre via
`docker-compose.yml` si Lichess l'exige.

## 📌 Avancement

| Étape | Sujet | État |
|---|---|---|
| 1 | Environnement de travail | ✅ Terminée |
| 2 | Briques Lichess et Stockfish + agrégation (3 routes, 36 tests) | ✅ Terminée |
| 3 | RAG Milvus (corpus WikiChess collecté manuellement) | ⏳ |
| 4 | API YouTube | ⏳ |
| 5 | Interface Angular | ⏳ |
| 6 | Packaging | ⏳ |
| 7 | Étude de faisabilité analyse vidéo | ⏳ |
