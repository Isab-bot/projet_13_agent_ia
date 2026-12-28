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
| MongoDB | Cache des réponses de l'agent (7 jours) |
| Angular | Interface utilisateur (échiquier + recommandations) |
| Docker Compose | Orchestration des services |

## 📁 Structure du projet

```
projet_13_agent_ia/
├── backend/                    # API FastAPI (projet uv, Python 3.13)
│   ├── app/
│   │   ├── main.py             # routes (guichets)
│   │   ├── config.py           # réglages (Lichess, Stockfish, agrégation, RAG, YouTube, LLM, cache)
│   │   ├── schemas.py          # formats de réponse (Pydantic)
│   │   ├── exceptions.py       # erreurs métier -> codes HTTP
│   │   ├── agent/              # agent LangGraph (état, nœuds, graphe, prompt)
│   │   └── services/           # logique métier, une brique par fichier
│   │       ├── fen_validator.py
│   │       ├── lichess.py
│   │       ├── stockfish.py
│   │       ├── aggregator.py   # tableau commun Lichess + Stockfish
│   │       ├── vector_search.py # recherche vectorielle WikiChess (Qwen3 + Milvus)
│   │       ├── youtube.py      # vidéos explicatives (YouTube Data API v3)
│   │       ├── cache.py        # cache des réponses de l'agent (MongoDB)
│   │       └── service_status.py # état des services, pour le bandeau de l'interface
│   ├── data/
│   │   └── wikichess_openings.jsonl  # corpus RAG (non versionné, voir plus bas)
│   ├── scripts/
│   │   ├── measure_depth.py        # mesure du réglage de profondeur Stockfish
│   │   ├── build_index.py          # import du corpus dans Milvus
│   │   ├── measure_embedding.py    # mesure bfloat16 / float32 du modèle
│   │   ├── evaluate_relevance.py   # test de pertinence de la recherche
│   │   ├── observe_youtube.py      # 1 appel réel : forme d'une réponse YouTube
│   │   ├── measure_youtube_relevance.py # bruit des résultats YouTube sur 8 ouvertures
│   │   ├── observe_agent.py        # agent complet : temps d'un cache miss et d'un cache hit
│   │   └── observe_cache.py        # lecture et écriture du cache, sans LLM
│   ├── tests/                  # tests unitaires, sans réseau, moteur, Milvus, MongoDB, modèle ni YouTube
│   └── Dockerfile              # image de l'API, avec Stockfish 19 et PyTorch CPU
├── frontend/                   # Interface Angular 22
│   └── src/app/
│       ├── agent/              # service qui appelle l'API, forme des données
│       ├── board/              # échiquier et champ FEN
│       ├── opening-panel/      # ouverture, position théorique ou non
│       ├── moves-table/        # coups de Lichess et de Stockfish
│       ├── explanation/        # texte du LLM et fiches du RAG
│       ├── videos/             # trois vidéos YouTube
│       └── status-bar/         # état des services
├── docker-compose.yml          # API + Milvus (standalone, etcd, minio) + MongoDB
├── .env.example                # Modèle des variables d'environnement
└── README.md
```

## 🚀 Démarrage rapide

### Prérequis

- Git
- Docker Desktop (Docker Compose v2)
- [uv](https://docs.astral.sh/uv/) (gestionnaire Python)
- [Node.js](https://nodejs.org) 22.22.3, 24.15 ou 26 au minimum, pour l'interface Angular
- Pour le développement local uniquement : [Stockfish 19](https://stockfishchess.org/download/),
  décompressé hors du projet (dans Docker, l'image l'installe elle-même)
- Un compte [Lichess](https://lichess.org) et un [jeton personnel](https://lichess.org/account/oauth/token/create)
  (aucune permission à cocher), demandé par l'explorateur d'ouvertures
- Une clé **YouTube Data API v3** : console [Google Cloud](https://console.cloud.google.com),
  créer un projet, activer « YouTube Data API v3 », puis *Identifiants → Créer des
  identifiants → Clé API*. Conseillé : restreindre la clé à « YouTube Data API v3 »
  (restriction d'API) ; pas de restriction d'application (la clé sert en local et dans Docker)
- [Ollama](https://ollama.com/download) installé sur la machine (hors Docker, pour utiliser
  la carte graphique), puis le modèle : `ollama pull llama3.1:8b` (4,9 Go). Vérification :
  `curl.exe http://localhost:11434` répond `Ollama is running`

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
| `MONGODB_URI` | Adresse de MongoDB (facultatif en local) | `mongodb://localhost:27017` |
| `YOUTUBE_API_KEY` | Clé YouTube Data API v3 (jamais versionnée) | vide |
| `CORS_ORIGINS` | Pages web autorisées à lire l'API, séparées par des virgules (facultatif) | `http://localhost:4200` |

Dans Docker, `STOCKFISH_PATH` est fixé par le `Dockerfile` (`/usr/local/bin/stockfish`) et
`MILVUS_URI` par `docker-compose.yml` (`http://standalone:19530`, nom du service Milvus dans
le réseau Docker), comme `MONGODB_URI` (`mongodb://mongodb:27017`) : le `.env` n'entre pas dans l'image. `YOUTUBE_API_KEY` est transmise au
seul conteneur `api` par `docker-compose.yml` (`YOUTUBE_API_KEY: ${YOUTUBE_API_KEY}`) : Docker
Compose lit la valeur dans le `.env` de la racine au lancement ; elle n'est jamais écrite dans
un fichier versionné.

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

Pour développer l'API en local (sur le port 8000) avec les bases dans Docker, démarrer Milvus
et MongoDB seuls : `docker compose up -d standalone mongodb` (démarre aussi `etcd` et `minio`,
pas `api`).

La première recherche après la création du conteneur `api` télécharge le modèle Qwen3
(~1,2 Go) dans le volume `hf_cache` ; les suivantes le réutilisent, même après une
reconstruction de l'image.

La version de Stockfish est fixée à un seul endroit : `ARG STOCKFISH_TAG=sf_19` dans
`backend/Dockerfile`. Elle doit rester identique à la version locale pour que les
évaluations soient les mêmes partout.

### Lancer l'interface

Le backend doit être démarré (étape précédente). Depuis la racine :

```bash
cd frontend
npm ci          # installe les versions exactes de package-lock.json
npm start       # page sur http://localhost:4200
npm test        # tests, sans API ni service
```

### Arrêt

```bash
docker compose down      # arrête et supprime les conteneurs ; les volumes sont conservés
```

`docker compose down -v` supprime aussi les volumes : la collection Milvus (à réimporter
avec `build_index`), le modèle Qwen3 (à retélécharger) et le cache MongoDB.

## 🔌 Routes de l'API

Préfixe commun : `/api/v1`. La FEN se place directement dans l'URL (Swagger encode les espaces).

| Route | Rôle | Réponse |
|---|---|---|
| `GET /healthcheck` | Signe de vie de l'API | `{"status": "ok", ...}` |
| `GET /status` | État des services utilisés par l'agent | Une ligne par service : `up`, `down` ou `unknown` (YouTube, non testé pour garder le quota) |
| `GET /moves/{fen}` | Coups théoriques (Lichess, parties de maîtres) | Coups, nombre de parties, % de résultats, ouverture |
| `GET /evaluate/{fen}` | Analyse Stockfish (profondeur 18) | 3 meilleurs coups, évaluation en centipawns ou mat, variante |
| `GET /analyze/{fen}` | Tableau commun Lichess + Stockfish | Une ligne par coup, rangs dans chaque source, cases vides si une source ne propose pas le coup |
| `GET /vector-search?query=...&top_k=3` | Recherche vectorielle dans le corpus WikiChess (Milvus) | Les `top_k` fiches les plus proches (1 à 8, 3 par défaut) : nom, ECO, coups, URL source, score de similarité cosinus |
| `GET /videos/{opening}` | Vidéos YouTube pour une ouverture (nom anglais, comme le renvoie Lichess, ex. `Sicilian Defense`) | 3 vidéos : sur l'ouverture d'abord (`kind: "opening"`), complétées si besoin par des vidéos générales (`kind: "general"`) ; titre, chaîne, lien, lien de lecture intégrée |
| `GET /videos` | Vidéos générales, quand aucune ouverture n'est identifiée | 3 vidéos `general` sur les principes d'ouverture |
| `GET /agent/{fen}` | **Agent complet** (LangGraph) : analyse, documents, vidéos et réponse rédigée par le LLM | Données structurées (`opening`, `moves`, `documents`, `videos`) + texte `answer` + `unavailable` (services en panne) |

Documentation interactive : http://localhost:8000/docs

### Codes de réponse

| Code | Cas |
|---|---|
| `200` | Réponse normale. Pour `/analyze`, aussi quand **une seule** source est indisponible (tableau partiel, `lichess_available` ou `stockfish_available` à `false`). Pour `/videos/{opening}`, aussi quand les vidéos ciblées sont trouvées mais que le complément général échoue (moins de 3 vidéos). Pour `/agent`, aussi quand un ou plusieurs services sont en panne (réponse partielle, services listés dans `unavailable`, `answer: null` si le LLM est indisponible) |
| `422` | FEN invalide (mal écrite ou position impossible) ; pour `/vector-search`, question de moins de 2 ou plus de 200 caractères, ou `top_k` hors de 1 à 8 ; pour `/videos/{opening}`, nom de moins de 2 ou plus de 100 caractères (refusé avant tout appel à YouTube) |
| `503` | Service externe indisponible : Lichess (`/moves`), Stockfish (`/evaluate`), les deux (`/analyze`), Milvus (`/vector-search`) ou YouTube (`/videos`, `/videos/{opening}` : clé absente, quota dépassé, clé refusée, réseau). Inclut le cas où Lichess limite nos requêtes (il répond `429` à l'API) : le client reçoit `503`, car ce n'est pas lui qui a dépassé une limite |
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
| `YOUTUBE_KEYWORDS` | `chess opening tutorial` | Ajoutés au nom de l'ouverture (mots-clés de la consigne) |
| `YOUTUBE_LANGUAGE` | `en` | Les noms d'ouverture de Lichess sont en anglais ; contenu d'échecs plus abondant |
| `YOUTUBE_MAX_VIDEOS` | 3 | Toujours 3 vidéos affichées (mentorat) |
| `YOUTUBE_SEARCH_POOL` | 5 | Résultats demandés pour en garder 3 de chaînes différentes ; 5 ont suffi pour les 8 ouvertures du corpus (`scripts/measure_youtube_relevance.py`), même coût en quota |
| `YOUTUBE_GENERAL_QUERY` | `chess opening principles for beginners` | Vidéos générales (aucune ouverture identifiée, ou complément) |
| `YOUTUBE_GENERAL_POOL` / `YOUTUBE_GENERAL_CACHE_S` | 10 / 24 h | Une recherche générale de 10 vidéos gardée en mémoire 24 h ; 3 tirées au hasard à chaque demande |
| `YOUTUBE_TIMEOUT_S` | 5 s | Comme Lichess : un utilisateur attend la réponse |
| `CACHE_TTL_S` | 7 jours | Le prompt et le corpus vont évoluer : une durée plus longue garderait des réponses obsolètes |
| `MONGODB_TIMEOUT_MS` | 2 s | Si MongoDB est en panne, l'agent continue sans cache après 2 s (30 s par défaut dans PyMongo) |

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

## 🎬 Vidéos YouTube

### Fonctionnement

1. **Recherche ciblée** (1 recherche) : `"{nom de l'ouverture} chess opening tutorial"`, vidéos
   intégrables (`videoEmbeddable`) en anglais (`relevanceLanguage`), dans l'ordre de
   pertinence de YouTube.
2. **Une vidéo par chaîne** : la première rencontrée, pour proposer 3 explications
   différentes plutôt que deux versions du même cours.
3. **Toujours 3 vidéos** : s'il en manque, complément par des vidéos générales tirées au
   hasard dans une réserve, sans répéter une vidéo ni une chaîne déjà présentes. Chaque
   vidéo porte `kind` (`opening` ou `general`) : l'interface et l'agent savent ainsi lesquelles
   portent sur l'ouverture.
4. **Réserve générale** : 1 recherche de 10 vidéos, gardée en mémoire 24 h.

Pour chaque vidéo : `video_id`, `title` (caractères HTML décodés, ex. `&#39;` → `'`),
`channel`, `url` (lien à ouvrir) et `embed_url` (lecteur à intégrer dans une page).

### Choix issus de l'observation et de la mesure

- `scripts/observe_youtube.py` (1 recherche) : la recherche (`search.list`, partie `snippet`)
  ne renvoie ni vues ni durée ; les vues demanderaient un second appel (`videos.list`). Elles
  ne sont pas utilisées : la popularité ne mesure pas la pertinence pédagogique.
- `scripts/measure_youtube_relevance.py` (8 recherches, les 8 ouvertures du corpus) :
  0 vidéo hors sujet sur 24 retenues, 3 douteuses (titre ambigu), 0 vidéo très courte ;
  même chaîne deux fois dans les 3 premières pour 2 ouvertures sur 8 → règle « une vidéo
  par chaîne ». Aucun filtre sur la durée ni sur les titres : aucun problème observé.

### Quota

L'API YouTube Data v3 limite les recherches (environ 100 par jour par défaut, remise à zéro
à minuit heure du Pacifique). Une demande d'ouverture coûte 1 recherche ; la réserve
générale 1 par jour. Les tests n'appellent jamais YouTube (faux client). Les deux scripts
ci-dessus consomment du quota : à lancer ponctuellement.

```bash
cd backend
uv run python -m scripts.observe_youtube             # 1 recherche
uv run python -m scripts.measure_youtube_relevance   # 8 recherches
```

## 🤖 Agent LangGraph

L'agent orchestre les services existants dans un graphe (dossier `backend/app/agent/`) :

| Fichier | Rôle |
|---|---|
| `state.py` | `AgentState` : l'état commun (`fen`, `opening`, `moves`, `documents`, `videos`, `answer`, `unavailable`, `cache`) |
| `nodes.py` | 6 nœuds : chacun lit l'état, appelle un service, écrit son résultat |
| `graph.py` | Assemblage des nœuds et des transitions |
| `prompts.py` | Prompt du LLM : règles fixes (message *system*) et données de l'analyse (message *user*) |

```
FEN → Lire le cache (MongoDB) → réponse déjà connue ?
        oui (hit)  → Vidéos (YouTube) → réponse
        non (miss) → Analyser (Lichess + Stockfish)
                   → Documents (Milvus), seulement si une ouverture est identifiée
                   → Rédiger (LLM)
                   → Écrire le cache (MongoDB), seulement si la réponse est complète
                   → Vidéos (YouTube) → réponse
```

### Choix

| Choix | Raison |
|---|---|
| Un seul appel au LLM, après toutes les données (bilan de mentorat du 15/12) | Il voit toutes les données à la fois (réponse cohérente) ; un seul appel (temps) |
| RAG seulement si une ouverture est identifiée | Éviter des documents hors sujet |
| LLM local : Ollama, `llama3.1:8b`, température 0 | Données sur la machine, carte graphique (8 Go de VRAM) ; choisi pour l'ancrage ; température 0 pour des réponses fidèles et reproductibles. Changer de modèle = `OLLAMA_MODEL` dans `config.py` (repli prévu : `mistral`) |
| Bibliothèque `langchain-ollama` | Même interface que `ChatMistralAI` : comparaison avec Mistral facile |
| Les nœuds appellent les fonctions des services, pas les routes | Pas d'aller-retour HTTP ; les exceptions des services servent directement au repli |
| Repli dans chaque nœud | Un service en panne ne bloque pas la réponse (même principe que `/analyze`) : valeur vide + nom du service dans `unavailable` (réducteur `operator.add`). Une FEN invalide n'a pas de repli (422) |

Dans Docker, Ollama tourne sur la machine hôte : le conteneur `api` le joint par
`OLLAMA_BASE_URL: http://host.docker.internal:11434` (`docker-compose.yml`). Sans Ollama,
l'agent répond quand même, avec `answer: null` et `unavailable: ["llm"]`.

Observation (consomme environ 3 recherches YouTube) :

```bash
cd backend
uv run python -m scripts.observe_agent   # 2 positions, demandées 2 fois : miss puis hit
```

## 🗄️ Cache MongoDB

Une position déjà analysée est renvoyée sans rappeler Lichess, Stockfish, Milvus ni le LLM.

| Mesures du 23/12/2026 | Cache miss | Cache hit |
|---|---|---|
| Italian Game, API sur Windows (modèles déjà chargés) | environ 13 s | 0,5 s |
| Position de départ, API sur Windows (vidéos de la réserve en mémoire) | 9,6 s | moins de 0,1 s |
| Défense sicilienne, API dans Docker | 24,6 s | 0,9 s |

### Choix

| Choix | Raison |
|---|---|
| Cache de la réponse de l'agent, **sans les vidéos** | Le LLM n'est plus appelé pour une position connue ; les vidéos restent renouvelées. Le LLM ne présente donc plus les vidéos dans son texte |
| Clé = FEN sans ses deux compteurs (`board.epd()`) | La même position donne la même clé, quel que soit l'ordre des coups |
| Seulement les réponses complètes | Une panne de quelques minutes ne doit pas figer une réponse partielle pendant 7 jours. Une panne de YouTube n'empêche pas l'écriture |
| Index TTL de 7 jours sur `created_at` | MongoDB supprime lui-même les réponses anciennes |
| MongoDB en panne : l'agent continue sans cache | MongoDB n'est pas indispensable : réponse complète mais plus lente, panne écrite dans les logs |
| Cache géré par deux nœuds du graphe | Toute la logique de l'agent reste au même endroit |

MongoDB est accessible seulement depuis la machine (`127.0.0.1:27017`), sans mot de passe :
acceptable pour un POC sans donnée personnelle, à protéger en production.

### Vider le cache

À faire après une modification du prompt, du modèle, du corpus ou du format des réponses
(depuis la racine) :

```bash
docker compose exec mongodb mongosh chess_agent --quiet --eval "db.agent_responses.deleteMany({})"
```

## 🖥️ Interface Angular

Une seule page. Un composant par zone, et un seul fichier qui appelle l'API
(`agent/agent.service.ts`).

| Zone | Contenu | Source |
|---|---|---|
| Bandeau d'état | Vert, rouge ou gris pour chaque service | `/status` ; dernière analyse pour YouTube |
| Ouverture | Nom, code ECO, trait, position théorique ou non | `opening`, `fen`, `moves` |
| Échiquier | Pièces à déplacer, champ FEN synchronisé, boutons « Analyser » et « Nouvelle partie » | `ngx-chess-board` |
| Coups recommandés | Parties de maîtres, résultats, évaluation | `moves`, sans passer par le LLM |
| Vidéos | Trois lecteurs intégrés et leurs liens | `videos` |
| Explication | Texte du LLM affiché mot par mot, puis fiches du RAG | `answer`, `documents` |

### Choix

| Choix | Raison |
|---|---|
| `ngx-chess-board` 2.2.3 | Bibliothèque de la consigne. La 3.0.0 est inutilisable (publiée sans être compilée). La 2.2.3 vise Angular 13 : `overrides` (`package.json`) lui fait accepter Angular 22 |
| `lodash` remplacée par `lodash-es` | `ngx-chess-board` importe `lodash` sans la déclarer ; la version ES fonctionne aussi dans les tests |
| Bouton « Analyser » plutôt qu'un appel à chaque coup | Pas d'analyse pour des positions déjà dépassées ; quota YouTube préservé |
| FEN contrôlée dans la page, puis dans l'API | Réponse immédiate à l'utilisateur ; l'API garde le dernier mot (`422`) |
| Texte du LLM affiché mot par mot | Effet visuel seulement : le texte est déjà reçu en entier. Un vrai streaming demanderait de modifier le graphe et le cache |
| Route `/status` plutôt que `unavailable` | Lors d'un cache hit, les services ne sont pas appelés : `unavailable` est vide même s'ils sont arrêtés |

## ⚠️ Limites connues

- **Agent, ancrage** : sur une position avec ouverture, `llama3.1:8b` ajoute des
  explications malgré la consigne et se trompe sur les pièces (ex. `Bc5` présenté comme
  un coup de cavalier) ; il a aussi annoncé des coups « pour les Blancs » alors que les noirs
  jouent (le trait n'est pas encore donné en clair dans les données). Correctifs prévus dans
  `prompts.py`, puis comparaison avec `mistral`.
- **Agent, corpus RAG** : les fiches ne contiennent aucun texte explicatif (nom, famille,
  ECO, coups, lien) : le LLM ne peut pas expliquer les idées stratégiques. 3 fiches sont
  toujours transmises, même hors sujet (mélange possible).
- **Agent, nombres altérés** : malgré la température 0, le LLM a une fois déformé un nombre
  (1 075 515 parties au lieu de 1 070 515). L'interface affiche donc les données de `moves`
  et signale que le texte `answer` peut contenir des erreurs.
- **Agent, temps** : environ 13 s pour une nouvelle position, jusqu'à 50 s au premier appel
  (chargement des modèles) ; moins d'une seconde si la réponse est en cache.

- Le jeton Lichess est lu depuis `.env` en local, mais n'est pas encore transmis au conteneur
  Docker. L'explorateur `/masters` répond actuellement sans jeton ; à transmettre via
  `docker-compose.yml` si Lichess l'exige.
- **RAG, score de pertinence** : aucun seuil ne sépare une réponse pertinente d'une question
  hors sujet (« Partie de tennis » obtient 0,385, plus que la bonne réponse à « 1.c4 »,
  0,292). Le score se compare entre les fiches d'une même question.
- **RAG, reconstruction complète** : adaptée à un petit corpus. Pour un corpus volumineux,
  il faudrait un identifiant stable (tiré de `source_url`) et une mise à jour (*upsert*)
  plutôt que de tout réencoder.
- **YouTube, langue** : vidéos en anglais uniquement (noms d'ouverture de Lichess en
  anglais) ; peu adapté à un débutant non anglophone.
- **YouTube, pertinence** : la recherche se fait par mots-clés, pas par sens (ex. une vidéo
  « Anti-Sicilian », qui enseigne le point de vue opposé, a été observée une fois). Les
  vidéos générales ne portent pas sur la position étudiée : elles sont signalées par
  `kind: "general"`.
- **YouTube, réserve générale** : gardée en mémoire de l'API, donc vidée à chaque
  redémarrage (1 recherche de plus).
- **YouTube, lecture intégrée** : `embed_url` ouvert seul dans un onglet donne l'erreur 153
  (YouTube vérifie la page qui intègre le lecteur). Il fonctionne dans l'interface, dans une
  `<iframe>` avec `referrerpolicy="strict-origin-when-cross-origin"`.
- **Interface, échiquier** : `ngx-chess-board` n'est plus mise à jour depuis 2023. Taille fixe
  (400 px), donc peu adaptée à un téléphone.
- **Interface, Docker** : la page se lance avec `npm start` ; son conteneur viendra à l'étape 8.
- **Image Docker** : PyTorch est installé en version CPU (dépôt `pytorch-cpu` déclaré dans
  `backend/pyproject.toml`). La version GPU distribuée par défaut sous Linux portait
  l'image à 9,9 Go sans carte graphique pour s'en servir ; elle fait 2,5 Go en version CPU.

## 📌 Avancement

| Étape | Sujet | État |
|---|---|---|
| 1 | Environnement de travail | ✅ Terminée |
| 2 | Briques Lichess et Stockfish + agrégation (3 routes, 36 tests) | ✅ Terminée |
| 3 | RAG Milvus : corpus WikiChess, import, route `/vector-search`, 49 tests, pertinence mesurée | ✅ Terminée |
| 4 | API YouTube : routes `/videos/{opening}` et `/videos`, toujours 3 vidéos, 72 tests | ✅ Terminée |
| 5 | Agent LangGraph : graphe à 4 nœuds, LLM local (Ollama), route `/agent`, repli par service, 85 tests | ✅ Fonctionnel (ancrage à améliorer) |
| 6 | Cache MongoDB : réponses de l'agent gardées 7 jours, graphe à 6 nœuds, 100 tests | ✅ Terminée |
| 7 | Interface Angular : échiquier, résultats, vidéos, état des services ; route `/status`, 107 tests backend et 9 tests d'interface | ✅ Terminée |
| 8 | Packaging | ⏳ |
| 9 | Étude de faisabilité analyse vidéo | ⏳ |