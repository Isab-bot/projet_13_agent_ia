"""Tests du service YouTube (sous-étapes 4.3 et 4.4 bis), sans réseau ni quota.

Un faux YouTube remplace le vrai : chaque test choisit la réponse simulée pour
chaque requête, comme FakeMilvus dans test_vector_search.py.
"""

import random

import httplib2
import pytest
from googleapiclient.errors import HttpError

from app.config import YOUTUBE_GENERAL_QUERY
from app.services import youtube
from app.services.youtube import YouTubeUnavailableError, general_videos, search_videos

SICILIAN_QUERY = "Sicilian Defense chess opening tutorial"


def items(*videos: tuple[str, str]) -> list[dict]:
    """Résultats au format de search.list : (videoId, chaîne) -> forme observée en 4.2."""
    return [
        {
            "id": {"kind": "youtube#video", "videoId": video_id},
            "snippet": {
                "title": f"Video {video_id}",
                "channelId": f"id-{channel}",
                "channelTitle": channel,
            },
        }
        for video_id, channel in videos
    ]


# Réserve générale : 10 vidéos de 10 chaînes différentes
GENERAL_ITEMS = items(*[(f"g{i}", f"General{i}") for i in range(10)])


class FakeYouTube:
    """Faux YouTube : `responses` associe une requête à des résultats ou à une erreur.

    Imite l'enchaînement de la bibliothèque Google : search().list(...).execute().
    Note chaque recherche envoyée (requête et paramètres).
    """

    def __init__(self, responses: dict) -> None:
        self.responses = responses
        self.calls: list[dict] = []

    def search(self):
        return self

    def list(self, **params):
        self.calls.append(params)
        return self

    def execute(self):
        response = self.responses[self.calls[-1]["q"]]
        if isinstance(response, Exception):
            raise response
        return {"items": response}

    # Pas d'annotation list[...] ici : dans cette classe, `list` désigne la méthode ci-dessus
    def queries(self):
        return [call["q"] for call in self.calls]


@pytest.fixture(autouse=True)
def empty_cache():
    """Chaque test commence avec une réserve générale vide."""
    youtube.clear_general_cache()
    yield
    youtube.clear_general_cache()


def test_three_targeted_videos_need_no_general_search() -> None:
    fake = FakeYouTube({SICILIAN_QUERY: items(("a", "A"), ("b", "B"), ("c", "C"))})

    result = search_videos("Sicilian Defense", client=fake)

    assert result.opening == "Sicilian Defense"
    assert result.query == SICILIAN_QUERY
    assert [v.video_id for v in result.videos] == ["a", "b", "c"]
    assert {v.kind for v in result.videos} == {"opening"}
    assert fake.queries() == [SICILIAN_QUERY]  # aucune recherche générale


def test_search_sends_the_filters_decided_in_4_2() -> None:
    fake = FakeYouTube({SICILIAN_QUERY: items(("a", "A"), ("b", "B"), ("c", "C"))})

    search_videos("Sicilian Defense", client=fake)

    params = fake.calls[0]
    assert params["type"] == "video"
    assert params["videoEmbeddable"] == "true"
    assert params["relevanceLanguage"] == "en"
    assert params["maxResults"] == 5


def test_one_video_per_channel_keeps_the_first() -> None:
    fake = FakeYouTube(
        {
            SICILIAN_QUERY: items(("a", "A"), ("a2", "A"), ("b", "B"), ("c", "C")),
        }
    )

    result = search_videos("Sicilian Defense", client=fake)

    assert [v.video_id for v in result.videos] == ["a", "b", "c"]  # "a2" écartée


def test_title_is_decoded_and_links_are_built() -> None:
    raw = items(("2miolLK8DiI", "A"))
    raw[0]["snippet"]["title"] = "AI&#39;s Best Opening"
    fake = FakeYouTube({SICILIAN_QUERY: raw, YOUTUBE_GENERAL_QUERY: GENERAL_ITEMS})

    video = search_videos("Sicilian Defense", client=fake).videos[0]

    assert video.title == "AI's Best Opening"
    assert video.url == "https://www.youtube.com/watch?v=2miolLK8DiI"
    assert video.embed_url == "https://www.youtube.com/embed/2miolLK8DiI"


def test_single_channel_is_completed_to_three_with_general_videos() -> None:
    same_channel = items(*[(f"a{i}", "A") for i in range(5)])
    fake = FakeYouTube(
        {SICILIAN_QUERY: same_channel, YOUTUBE_GENERAL_QUERY: GENERAL_ITEMS}
    )

    result = search_videos("Sicilian Defense", client=fake, rng=random.Random(0))

    assert len(result.videos) == 3
    assert [v.kind for v in result.videos] == ["opening", "general", "general"]
    assert result.videos[0].video_id == "a0"  # les vidéos ciblées d'abord


def test_general_videos_do_not_repeat_a_channel_already_present() -> None:
    # La vidéo ciblée vient de "General0", une chaîne aussi présente dans la réserve
    fake = FakeYouTube(
        {SICILIAN_QUERY: items(("a", "General0")), YOUTUBE_GENERAL_QUERY: GENERAL_ITEMS}
    )

    for seed in range(20):  # quel que soit le tirage
        result = search_videos("Sicilian Defense", client=fake, rng=random.Random(seed))
        channels = [v.channel for v in result.videos]
        assert len(channels) == len(set(channels)) == 3


def test_general_reserve_is_kept_in_memory() -> None:
    fake = FakeYouTube({YOUTUBE_GENERAL_QUERY: GENERAL_ITEMS})

    general_videos(client=fake)
    general_videos(client=fake)
    general_videos(client=fake)

    # 1 seule recherche pour 3 demandes
    assert fake.queries() == [YOUTUBE_GENERAL_QUERY]


def test_general_reserve_is_renewed_after_24_hours(monkeypatch) -> None:
    fake = FakeYouTube({YOUTUBE_GENERAL_QUERY: GENERAL_ITEMS})
    now = [1000.0]
    monkeypatch.setattr(youtube.time, "monotonic", lambda: now[0])

    general_videos(client=fake)
    now[0] += 24 * 60 * 60 + 1  # un peu plus de 24 h plus tard
    general_videos(client=fake)

    assert fake.queries() == [YOUTUBE_GENERAL_QUERY, YOUTUBE_GENERAL_QUERY]


def test_general_videos_without_opening() -> None:
    fake = FakeYouTube({YOUTUBE_GENERAL_QUERY: GENERAL_ITEMS})

    result = general_videos(client=fake, rng=random.Random(1))

    assert result.opening is None
    assert result.query == YOUTUBE_GENERAL_QUERY
    assert len(result.videos) == 3
    assert {v.kind for v in result.videos} == {"general"}


def test_no_targeted_video_gives_three_general_videos() -> None:
    fake = FakeYouTube({SICILIAN_QUERY: [], YOUTUBE_GENERAL_QUERY: GENERAL_ITEMS})

    result = search_videos("Sicilian Defense", client=fake)

    assert [v.kind for v in result.videos] == ["general"] * 3


def test_general_failure_returns_targeted_videos_only() -> None:
    fake = FakeYouTube(
        {
            SICILIAN_QUERY: items(("a", "A")),
            YOUTUBE_GENERAL_QUERY: TimeoutError("délai"),
        }
    )

    # Pas d'exception : résultat partiel (200 dans la route)
    result = search_videos("Sicilian Defense", client=fake)

    assert [v.video_id for v in result.videos] == ["a"]


@pytest.mark.parametrize("status", [400, 403, 500])
def test_http_error_raises_unavailable(status) -> None:
    error = HttpError(httplib2.Response({"status": status}), b"{}")
    fake = FakeYouTube({SICILIAN_QUERY: error})

    with pytest.raises(YouTubeUnavailableError, match=str(status)):
        search_videos("Sicilian Defense", client=fake)


def test_network_error_raises_unavailable() -> None:
    fake = FakeYouTube({SICILIAN_QUERY: TimeoutError("délai dépassé")})

    with pytest.raises(YouTubeUnavailableError, match="injoignable"):
        search_videos("Sicilian Defense", client=fake)


def test_missing_key_raises_without_calling_youtube(monkeypatch) -> None:
    monkeypatch.setattr(youtube, "YOUTUBE_API_KEY", "")
    monkeypatch.setattr(youtube, "build", lambda *a, **k: pytest.fail("YouTube appelé"))

    with pytest.raises(YouTubeUnavailableError, match="absente"):
        search_videos("Sicilian Defense")