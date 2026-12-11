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
│   │   ├── config.py           # réglages (Lichess, Stockfish, agrégation, RAG)
│   │   ├── schemas.py          # formats de réponse (Pydantic)
│   │   ├── exceptions.py       # erreurs métier -> codes HTTP
│   │   └── services/           # logique métier, une brique par fichier
│   │       ├── fen_validator.py
│   │       ├── lichess.py
│   │       ├── stockfish.py
│   │       ├── aggregator.py   # tableau commun Lichess + Stockfish
│   │       └── vector_search.py # recherche vectorielle WikiChess (Qwen3 + Milvus)
│   ├── data/
│   │   └── wikichess_openings.jsonl  # corpus RAG (non versionné, voir plus bas)
│   ├── scripts/
│   │   ├── measure_depth.py        # mesure du réglage de profondeur Stockfish
│   │   ├── build_index.py          # import du corpus dans Milvus
│   │   ├── measure_embedding.py    # mesure bfloat16 / float32 du modèle
│   │   └── evaluate_relevance.py   # test de pertinence de la recherche
│   ├── tests/                  # tests unitaires, sans réseau, moteur, Milvus ni modèle
│   └── Dockerfile              # image de l'API, avec Stockfish 19 et PyTorch CPU
├── frontend/                   # Interface Angular (étape 5)
├── docker-compose.yml          # API + Milvus (standalone, etcd, minio)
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
| `MILVUS_URI` | Adresse de Milvus (facultatif en local) | `http://localhost:19530` |

Dans Docker, `STOCKFISH_PATH` est fixé par le `Dockerfile` (`/usr/local/bin/stockfish`) et
`MILVUS_URI` par `docker-compose.yml` (`http://standalone:19530`, nom du service Milvus dans
le réseau Docker) : le `.env` n'entre pas dans l'image.

### Environnement de développement (backend)

```bash
cd backend
uv sync --all-groups              # dépendances, outils de dev compris
uv run pytest -v                  # tests (sans réseau ni moteur)
uv run ruff check .               # qualité du code
uv run fastapi dev app/main.py    # API locale sur http://127.0.0.1:8000/docs
uv run python -m scripts.measure_depth   # mesure temps / profondeur Stockfish
```

Les commandes du RAG (Milvus démarré, voir plus bas) sont décrites dans la section
« Base documentaire (RAG) ».

### Lancement (Docker Compose)

Depuis la racine du projet :

```bash
docker compose up -d --build
docker compose ps        # attendre le statut (healthy) ; Milvus met environ 90 s
```

Pour développer l'API en local (sur le port 8000) avec Milvus dans Docker, démarrer Milvus
seul : `docker compose up -d standalone` (démarre aussi `etcd` et `minio`, pas `api`).

La première recherche après la création du conteneur `api` télécharge le modèle Qwen3
(~1,2 Go) dans le volume `hf_cache` ; les suivantes le réutilisent, même après une
reconstruction de l'image.

La version de Stockfish est fixée à un seul endroit : `ARG STOCKFISH_TAG=sf_19` dans
`backend/Dockerfile`. Elle doit rester identique à la version locale pour que les
évaluations soient les mêmes partout.

### Arrêt

```bash
docker compose down      # arrête et supprime les conteneurs ; les volumes sont conservés
```

`docker compose down -v` supprime aussi les volumes : la collection Milvus (à réimporter
avec `build_index`) et le modèle Qwen3 (à retélécharger).

## 🔌 Routes de l'API

Préfixe commun : `/api/v1`. La FEN se place directement dans l'URL (Swagger encode les espaces).

| Route | Rôle | Réponse |
|---|---|---|
| `GET /healthcheck` | Signe de vie de l'API | `{"status": "ok", ...}` |
| `GET /moves/{fen}` | Coups théoriques (Lichess, parties de maîtres) | Coups, nombre de parties, % de résultats, ouverture |
| `GET /evaluate/{fen}` | Analyse Stockfish (profondeur 18) | 3 meilleurs coups, évaluation en centipawns ou mat, variante |
| `GET /analyze/{fen}` | Tableau commun Lichess + Stockfish | Une ligne par coup, rangs dans chaque source, cases vides si une source ne propose pas le coup |
| `GET /vector-search?query=...&top_k=3` | Recherche vectorielle dans le corpus WikiChess (Milvus) | Les `top_k` fiches les plus proches (1 à 8, 3 par défaut) : nom, ECO, coups, URL source, score de similarité cosinus |

Documentation interactive : http://localhost:8000/docs

### Codes de réponse

| Code | Cas |
|---|---|
| `200` | Réponse normale. Pour `/analyze`, aussi quand **une seule** source est indisponible (tableau partiel, `lichess_available` ou `stockfish_available` à `false`) |
| `422` | FEN invalide (mal écrite ou position impossible) ; pour `/vector-search`, question de moins de 2 ou plus de 200 caractères, ou `top_k` hors de 1 à 8 |
| `503` | Service externe indisponible : Lichess (`/moves`), Stockfish (`/evaluate`), les deux (`/analyze`), ou Milvus (`/vector-search`). Inclut le cas où Lichess limite nos requêtes (il répond `429` à l'API) : le client reçoit `503`, car ce n'est pas lui qui a dépassé une limite |
| `500` | Erreur imprévue (le détail reste dans les logs du serveur) |

### Réglages (`backend/app/config.py`)

| Réglage | Valeur | Justification |
|---|---|---|
| `LICHESS_TIMEOUT_S` | 5 s | Un utilisateur attend la réponse |
| `STOCKFISH_DEPTH` | 18 | Mesuré avec `scripts/measure_depth.py` : évaluations plus proches de la profondeur 20 qu'à 15, en moins d'une seconde |
| `STOCKFISH_MULTIPV` / `AGGREGATE_TOP_N` | 3 | 3 recommandations par source (choix validé en mentorat) |
| `EMBEDDING_MODEL` | Qwen/Qwen3-Embedding-0.6B | Modèle local `sentence-transformers` suggéré par la consigne, multilingue (fiches en français et en anglais) |
| `EMBEDDING_DTYPE` | float32 | Mesuré avec `scripts/measure_embedding.py` : 0,09 s par question contre 0,34 s en bfloat16 sur CPU, vecteurs identiques à 0,9998 |
| `VECTOR_SEARCH_TOP_K` / `VECTOR_SEARCH_MAX_K` | 3 / 8 | 3 fiches par défaut ; 8 au maximum (taille du corpus) |
| `MILVUS_TIMEOUT_S` | 5 s | Comme Lichess : un utilisateur attend la réponse |

## 📚 Base documentaire (RAG)

Brique de **recherche** (Retrieval) : la rédaction de la réponse sera confiée au LLM de
l'agent LangGraph. La brique fonctionne seule, avant son intégration dans l'agent.

### Corpus WikiChess

- **Source** : [Wikichess (FICGS)](https://ficgs.com/wikichess_1.html), relevé **à la main**
  (le `robots.txt` du site restreint la collecte automatique).
- **Contenu** : 8 ouvertures (Italienne, Espagnole, Sicilienne, Française, Caro-Kann,
  Gambit dame, Indienne du roi, Anglaise), couvrant 1.e4, 1.d4, 1.c4 et les familles ECO A à E.
- **Conditions de réutilisation** : d'après les conditions du site (section « Propriété
  intellectuelle »), les textes et bases de données appartiennent à FICGS et ne peuvent pas
  être reproduits, mais les parties d'échecs peuvent être copiées en conservant la source.
  Le corpus ne contient donc que des informations factuelles (nom, code ECO, coups) et l'URL
  de chaque page, sans texte de description ni image.
- **Fichier non versionné** : `backend/data/wikichess_openings.jsonl` est exclu du dépôt
  (`.gitignore`) et transmis à part.

### Format attendu

Fichier JSONL, encodé en UTF-8 : une ouverture par ligne, 5 champs obligatoires.

```json
{"name": "Partie italienne (Italian Game)", "opening": "King's pawn game", "eco": "C50", "moves": "1.e4 e5 2.Nf3 Nc6 3.Bc4", "source_url": "https://ficgs.com/wikichess_45.html"}
```

| Champ | Contenu |
|---|---|
| `name` | Nom usuel en français et en anglais (cité sur la page) |
| `opening` | Étiquette `Opening` du PGN de la page |
| `eco` | Code ECO (A00 à E99) |
| `moves` | Suite de coups en notation algébrique anglaise (SAN) |
| `source_url` | Page Wikichess d'origine |

### Import dans Milvus

Placer le fichier dans `backend/data/`, démarrer Milvus, puis depuis `backend/` :

```bash
docker compose up -d standalone            # depuis la racine
uv run python -m scripts.build_index       # depuis backend/
```

Le script lit le JSONL (et refuse une fiche incomplète), vectorise chaque fiche avec
Qwen3-Embedding-0.6B (1024 dimensions) et **reconstruit entièrement** la collection
`wikichess_openings` (index `FLAT`, mesure `COSINE`) : relancé, il affiche toujours
8 fiches. À relancer seulement si le corpus change ou si les volumes Docker ont été effacés.

Chaque fiche est un seul morceau (pas de découpage : environ 80 caractères). Le texte
vectorisé assemble nom, étiquette, ECO et coups ; `name`, `eco`, `moves` et `source_url`
sont aussi stockés comme métadonnées.

### Pertinence mesurée

`uv run python -m scripts.evaluate_relevance` pose 17 questions à réponse connue
(+ 2 hors sujet) au vrai service : la bonne fiche arrive en 1re position pour **12/17**
et dans les 3 premières pour **16/17**.

| Type de question | En 1re position |
|---|---|
| Nom (français, anglais, sans accent) | 8/8 |
| Code ECO | 2/2 |
| Coups (ex. `1.e4 c5`) | 2/4 |
| Description en mots | 0/3 |

Le modèle compare le sens des mots, pas les positions d'échecs : il trouve une ouverture
par son **nom**. Pour l'agent, il est donc prévu d'interroger le RAG avec le nom
d'ouverture fourni par Lichess plutôt qu'avec les coups.

## ⚠️ Limites connues

- Le jeton Lichess est lu depuis `.env` en local, mais n'est pas encore transmis au conteneur
  Docker. L'explorateur `/masters` répond actuellement sans jeton ; à transmettre via
  `docker-compose.yml` si Lichess l'exige.
- **RAG, score de pertinence** : aucun seuil ne sépare une réponse pertinente d'une question
  hors sujet (« Partie de tennis » obtient 0,385, plus que la bonne réponse à « 1.c4 »,
  0,292). Le score se compare entre les fiches d'une même question.
- **RAG, reconstruction complète** : adaptée à un petit corpus. Pour un corpus volumineux,
  il faudrait un identifiant stable (tiré de `source_url`) et une mise à jour (*upsert*)
  plutôt que de tout réencoder.
- **Image Docker** : PyTorch est installé en version CPU (dépôt `pytorch-cpu` déclaré dans
  `backend/pyproject.toml`). La version GPU distribuée par défaut sous Linux portait
  l'image à 9,9 Go sans carte graphique pour s'en servir ; elle fait 2,5 Go en version CPU.

## 📌 Avancement

| Étape | Sujet | État |
|---|---|---|
| 1 | Environnement de travail | ✅ Terminée |
| 2 | Briques Lichess et Stockfish + agrégation (3 routes, 36 tests) | ✅ Terminée |
| 3 | RAG Milvus : corpus WikiChess, import, route `/vector-search`, 49 tests, pertinence mesurée | ✅ Terminée |
| 4 | API YouTube | ⏳ |
| 5 | Interface Angular | ⏳ |
| 6 | Packaging | ⏳ |
| 7 | Étude de faisabilité analyse vidéo | ⏳ |