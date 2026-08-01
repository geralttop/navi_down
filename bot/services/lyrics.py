import logging
import re
import time
from typing import Any

import requests
from bs4 import BeautifulSoup
from spotdl.providers.lyrics.genius import Genius
from spotdl.utils.config import GlobalConfig
from spotdl.utils.formatter import ratio, slugify
from spotdl.utils.matching import based_sort

from bot.config import settings
from bot.models import LyricsCandidate, TrackMetadata

logger = logging.getLogger(__name__)

MIN_SCORE = 55
AUTO_SCORE = 85
CLOSE_SCORE_GAP = 10
MAX_CANDIDATES = 5


class ResilientGenius(Genius):
    def __init__(
        self,
        access_token: str,
        *,
        timeout: int,
        retries: int,
    ) -> None:
        super().__init__(access_token)
        self._timeout = timeout
        self._retries = max(1, retries)

    def _request(self, method: str, url: str, **kwargs: Any) -> requests.Response:
        last_exc: Exception | None = None
        for attempt in range(self._retries):
            try:
                response = self.session.request(
                    method,
                    url,
                    timeout=self._timeout,
                    proxies=GlobalConfig.get_parameter("proxies"),
                    **kwargs,
                )
                response.raise_for_status()
                return response
            except requests.RequestException as exc:
                last_exc = exc
                logger.warning(
                    "Genius request failed (%s/%s) %s %s: %s",
                    attempt + 1,
                    self._retries,
                    method,
                    url,
                    exc,
                )
                if attempt + 1 < self._retries:
                    time.sleep(1.5 * (attempt + 1))
        raise RuntimeError(
            f"Genius API недоступен после {self._retries} попыток: {last_exc}"
        ) from last_exc

    def get_results(self, name: str, artists: list[str], **_) -> dict[str, str]:
        artists_str = ", ".join(artists)
        title = f"{name} - {artists_str}"

        search_response = self._request(
            "GET",
            "https://api.genius.com/search",
            params={"q": title},
            headers=self.headers,
        )

        results: dict[str, str] = {}
        for hit in search_response.json()["response"]["hits"]:
            results[hit["result"]["full_title"]] = hit["result"]["id"]

        return results

    def search_raw(self, query: str) -> dict[str, str]:
        search_response = self._request(
            "GET",
            "https://api.genius.com/search",
            params={"q": query},
            headers=self.headers,
        )

        results: dict[str, str] = {}
        for hit in search_response.json()["response"]["hits"]:
            results[hit["result"]["full_title"]] = hit["result"]["id"]

        return results

    def extract_lyrics(self, url: str, **_) -> str | None:
        song_response = self._request(
            "GET",
            f"https://api.genius.com/songs/{url}",
            headers=self.headers,
        )
        page_url = song_response.json()["response"]["song"]["url"]

        soup = None
        for _ in range(self._retries):
            page_response = self._request(
                "GET",
                page_url,
                headers=self.headers,
            )
            soup = BeautifulSoup(
                page_response.text.replace("<br/>", "\n"),
                "html.parser",
            )
            break

        if soup is None:
            return None

        lyrics_div = soup.select_one("div.lyrics")
        lyrics_container = soup.select("div[class^=Lyrics__Container]")

        lyrics_header = soup.select_one("div[class^=LyricsHeader__Container]")
        if lyrics_header:
            lyrics_header.decompose()

        if lyrics_div:
            lyrics = lyrics_div.get_text()
        elif lyrics_container:
            lyrics = "\n".join(con.get_text() for con in lyrics_container)
        else:
            return None

        if not lyrics:
            return None

        lyrics = lyrics.strip()
        for to_remove in ["desc", "Desc"]:
            lyrics.replace(to_remove, "", 1)

        return lyrics


def parse_artists(artist: str) -> list[str]:
    if not artist:
        return ["Unknown"]
    parts = re.split(r",|&| feat\.? | ft\.? ", artist, flags=re.IGNORECASE)
    return [part.strip() for part in parts if part.strip()] or ["Unknown"]


def _get_genius_client() -> ResilientGenius:
    token = settings.genius_access_token.strip()
    if not token:
        raise ValueError(
            "GENIUS_ACCESS_TOKEN не задан. Получи токен на https://genius.com/api-clients"
        )
    return ResilientGenius(
        token,
        timeout=settings.genius_request_timeout,
        retries=settings.genius_request_retries,
    )


def _score_candidate(result_title: str, title: str, artists: list[str]) -> int:
    result_slug = slugify(result_title)
    match_slug = slugify(f"{title} - {', '.join(artists)}")

    res_list, song_list = based_sort(result_slug.split("-"), match_slug.split("-"))
    result_joined = "-".join(res_list)
    match_joined = "-".join(song_list)
    return int(ratio(result_joined, match_joined))


def _score_against_query(result_title: str, query: str) -> int:
    return int(ratio(slugify(result_title), slugify(query)))


def search_genius_candidates(title: str, artist: str) -> list[LyricsCandidate]:
    if not title.strip():
        return []

    artists = parse_artists(artist)
    client = _get_genius_client()
    results = client.get_results(title, artists)

    scored: list[LyricsCandidate] = []
    for result_title, genius_id in results.items():
        score = _score_candidate(result_title, title, artists)
        if score < MIN_SCORE:
            continue
        scored.append(
            LyricsCandidate(
                genius_id=str(genius_id),
                title=result_title,
                score=score,
            )
        )

    scored.sort(key=lambda item: item.score, reverse=True)
    return scored[:MAX_CANDIDATES]


def search_genius_by_query(query: str) -> list[LyricsCandidate]:
    if not query.strip():
        return []

    client = _get_genius_client()
    results = client.search_raw(query.strip())

    scored: list[LyricsCandidate] = []
    for result_title, genius_id in results.items():
        scored.append(
            LyricsCandidate(
                genius_id=str(genius_id),
                title=result_title,
                score=_score_against_query(result_title, query),
            )
        )

    scored.sort(key=lambda item: item.score, reverse=True)
    return scored[:MAX_CANDIDATES]


def fetch_genius_lyrics(genius_id: str) -> str:
    client = _get_genius_client()
    lyrics = client.extract_lyrics(genius_id)
    if not lyrics:
        raise ValueError("Genius не вернул текст для выбранного варианта")
    return lyrics.strip()


def should_auto_apply(candidates: list[LyricsCandidate]) -> bool:
    if not candidates:
        return False
    if candidates[0].score < AUTO_SCORE:
        return False
    if len(candidates) > 1 and candidates[0].score - candidates[1].score < CLOSE_SCORE_GAP:
        return False
    return True


def should_apply_in_batch(
    candidates: list[LyricsCandidate],
    *,
    no_confirm: bool,
) -> bool:
    if not candidates:
        return False
    if no_confirm:
        return candidates[0].score >= MIN_SCORE
    return should_auto_apply(candidates)


def should_show_picker(candidates: list[LyricsCandidate], *, album_mode: bool) -> bool:
    if not candidates:
        return False
    if album_mode:
        return not should_auto_apply(candidates)
    if len(candidates) > 1 and candidates[0].score - candidates[1].score < CLOSE_SCORE_GAP:
        return True
    return True


def search_for_track(meta: TrackMetadata) -> list[LyricsCandidate]:
    return search_genius_candidates(meta.title, meta.artist)


def apply_lyrics_to_track(meta: TrackMetadata, lyrics: str) -> None:
    meta.lyrics = lyrics
    meta.lyrics_source = "genius"


def apply_manual_lyrics_to_track(meta: TrackMetadata, lyrics: str) -> None:
    meta.lyrics = lyrics.strip()
    meta.lyrics_source = "manual"


def candidate_label(candidate: LyricsCandidate, max_len: int = 60) -> str:
    label = f"{candidate.score}% — {candidate.title}"
    if len(label) > max_len:
        return label[: max_len - 3] + "..."
    return label


def overwrite_mode_label(mode: str | None) -> str:
    return "all" if mode == "all" else "empty_only"
