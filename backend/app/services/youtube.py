"""Service YouTube : 3 vidéos explicatives, ciblées sur une ouverture ou générales.

Entrées : le nom d'une ouverture, en anglais comme le renvoie Lichess (search_videos),
          ou rien quand aucune ouverture n'est identifiée (general_videos).
Sortie : VideoSearchResult, 3 vidéos ; chacune porte kind = "opening" ou "general".
Erreur : YouTubeUnavailableError (clé absente, quota dépassé, clé refusée, délai dépassé,
         réseau), traduite en 503 par app/exceptions.py.

Même plan que app/services/lichess.py ; l'appel passe par la bibliothèque Google
google-api-python-client (consigne) au lieu de httpx.
Filtres décidés après observation et mesure (sous-étape 4.2) : vidéos intégrables,
anglais, ordre de pertinence de YouTube, une seule vidéo par chaîne.
Toujours 3 vidéos (bilan de mentorat du 15/12) : on complète avec des vidéos générales,
tirées au hasard dans une réserve gardée en mémoire 24 h (1 recherche générale par jour).
"""

import html
import logging
import random
import time

import httplib2
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from app.config import (
    YOUTUBE_API_KEY,
    YOUTUBE_GENERAL_CACHE_S,
    YOUTUBE_GENERAL_POOL,
    YOUTUBE_GENERAL_QUERY,
    YOUTUBE_KEYWORDS,
    YOUTUBE_LANGUAGE,
    YOUTUBE_MAX_VIDEOS,
    YOUTUBE_SEARCH_POOL,
    YOUTUBE_TIMEOUT_S,
)
from app.schemas import Video, VideoSearchResult

logger = logging.getLogger(__name__)

# Réserve de vidéos générales gardée en mémoire (vidée si l'API redémarre)
_general_cache: dict = {"videos": [], "fetched_at": None}


class YouTubeUnavailableError(Exception):
    """YouTube n'a pas fourni de réponse exploitable."""


def clear_general_cache() -> None:
    """Vide la réserve de vidéos générales (utilisé par les tests)."""
    _general_cache["videos"] = []
    _general_cache["fetched_at"] = None


def _get_client(client):
    """Renvoie le client fourni (tests) ou en crée un avec la clé et un délai d'attente."""
    if client is not None:
        return client
    if not YOUTUBE_API_KEY:
        # Inutile d'appeler YouTube : la requête serait refusée (et compterait dans le quota)
        logger.error("YouTube : YOUTUBE_API_KEY absente")
        raise YouTubeUnavailableError("Clé YouTube absente (YOUTUBE_API_KEY)")
    http = httplib2.Http(timeout=YOUTUBE_TIMEOUT_S)
    return build("youtube", "v3", developerKey=YOUTUBE_API_KEY, http=http)


def _search(client, query: str, max_results: int) -> list[dict]:
    """Envoie UNE recherche à YouTube (1 recherche du quota), ou lève YouTubeUnavailableError."""
    try:
        response = (
            client.search()
            .list(
                part="snippet",
                q=query,
                type="video",
                maxResults=max_results,
                videoEmbeddable="true",
                relevanceLanguage=YOUTUBE_LANGUAGE,
            )
            .execute()
        )
        return response.get("items", [])
    # 400 clé invalide, 403 quota dépassé ou clé refusée, 5xx
    except HttpError as error:
        status = error.resp.status
        logger.error("YouTube : statut HTTP %s", status)
        message = f"YouTube a répondu avec le statut {status}"
        raise YouTubeUnavailableError(message) from error
    except (OSError, httplib2.HttpLib2Error) as error:  # délai dépassé, réseau
        logger.error("YouTube : erreur réseau : %s", error)
        raise YouTubeUnavailableError("YouTube est injoignable") from error


def _select(items: list[dict], limit: int, kind: str) -> list[Video]:
    """Garde au plus `limit` vidéos, une par chaîne, dans l'ordre reçu (pertinence YouTube)."""
    videos: list[Video] = []
    seen_channels: set[str] = set()
    for item in items:
        snippet = item["snippet"]
        channel_id = snippet["channelId"]
        if channel_id in seen_channels:
            continue  # chaîne déjà présente : on garde la première rencontrée
        seen_channels.add(channel_id)
        video_id = item["id"]["videoId"]
        videos.append(
            Video(
                video_id=video_id,
                title=html.unescape(snippet["title"]),  # &#39; -> '
                channel=snippet["channelTitle"],
                url=f"https://www.youtube.com/watch?v={video_id}",
                embed_url=f"https://www.youtube.com/embed/{video_id}",
                kind=kind,
            )
        )
        if len(videos) == limit:
            break
    return videos


def _general_pool(client) -> list[Video]:
    """Réserve de vidéos générales : 1 recherche, puis gardée en mémoire 24 h."""
    fetched_at = _general_cache["fetched_at"]
    if (
        fetched_at is not None
        and time.monotonic() - fetched_at < YOUTUBE_GENERAL_CACHE_S
    ):
        return _general_cache["videos"]
    items = _search(_get_client(client), YOUTUBE_GENERAL_QUERY, YOUTUBE_GENERAL_POOL)
    _general_cache["videos"] = _select(items, YOUTUBE_GENERAL_POOL, kind="general")
    _general_cache["fetched_at"] = time.monotonic()
    logger.info(
        "YouTube : réserve générale renouvelée (%d vidéos)",
        len(_general_cache["videos"]),
    )
    return _general_cache["videos"]


def _complete(videos: list[Video], client, rng) -> list[Video]:
    """Complète jusqu'à YOUTUBE_MAX_VIDEOS avec des vidéos générales tirées au hasard,
    sans répéter une vidéo ni une chaîne déjà présentes."""
    missing = YOUTUBE_MAX_VIDEOS - len(videos)
    if missing <= 0:
        return videos
    taken_ids = {video.video_id for video in videos}
    taken_channels = {video.channel for video in videos}
    candidates = [
        video
        for video in _general_pool(client)
        if video.video_id not in taken_ids and video.channel not in taken_channels
    ]
    return videos + rng.sample(candidates, min(missing, len(candidates)))


def search_videos(opening: str, client=None, rng=random) -> VideoSearchResult:
    """3 vidéos pour une ouverture : ciblées d'abord, complétées par des générales.

    `client` et `rng` permettent aux tests d'injecter un faux YouTube (aucun quota)
    et un tirage prévisible.
    """
    query = f"{opening} {YOUTUBE_KEYWORDS}"
    client = _get_client(client)
    videos = _select(
        _search(client, query, YOUTUBE_SEARCH_POOL), YOUTUBE_MAX_VIDEOS, "opening"
    )
    try:
        videos = _complete(videos, client, rng)
    except YouTubeUnavailableError:
        # Les vidéos ciblées sont là : résultat partiel plutôt qu'une erreur (comme /analyze)
        logger.warning(
            "YouTube : complément général impossible, %d vidéo(s) ciblée(s)",
            len(videos),
        )
    return VideoSearchResult(opening=opening, query=query, videos=videos)


def general_videos(client=None, rng=random) -> VideoSearchResult:
    """3 vidéos générales, quand aucune ouverture n'est identifiée."""
    videos = _complete([], client, rng)
    return VideoSearchResult(opening=None, query=YOUTUBE_GENERAL_QUERY, videos=videos)