import re
from urllib.parse import urlparse

from bot.models import LinkType, ParsedUrl, Platform

SPOTIFY_PATTERNS = {
    LinkType.TRACK: re.compile(
        r"https?://open\.spotify\.com/(?:intl-[a-z]+/)?track/([a-zA-Z0-9]+)"
    ),
    LinkType.ALBUM: re.compile(
        r"https?://open\.spotify\.com/(?:intl-[a-z]+/)?album/([a-zA-Z0-9]+)"
    ),
    LinkType.PLAYLIST: re.compile(
        r"https?://open\.spotify\.com/(?:intl-[a-z]+/)?playlist/([a-zA-Z0-9]+)"
    ),
}

SOUNDCLOUD_SET_PATTERN = re.compile(
    r"https?://(?:www\.)?soundcloud\.com/[^/]+/sets/[^/?#]+",
    re.IGNORECASE,
)
SOUNDCLOUD_TRACK_PATTERN = re.compile(
    r"https?://(?:www\.)?soundcloud\.com/[^/]+/[^/?#]+(?:\?.*)?$",
    re.IGNORECASE,
)

YOUTUBE_HOSTS = ("youtube.com", "www.youtube.com", "music.youtube.com", "youtu.be")
YOUTUBE_PLAYLIST_PATTERN = re.compile(r"[?&]list=([a-zA-Z0-9_-]+)")
YOUTUBE_VIDEO_PATTERN = re.compile(
    r"(?:v=|youtu\.be/)([a-zA-Z0-9_-]{11})",
)
YOUTUBE_MUSIC_ALBUM_PATTERN = re.compile(
    r"https?://music\.youtube\.com/album/[a-zA-Z0-9_-]+",
    re.IGNORECASE,
)


def parse_url(text: str) -> ParsedUrl | None:
  url = _extract_url(text)
  if not url:
    return None

  parsed = urlparse(url)
  host = parsed.netloc.lower()

  if "spotify.com" in host:
    return _parse_spotify(url)

  if "soundcloud.com" in host:
    return _parse_soundcloud(url)

  if _is_youtube_host(host):
    return _parse_youtube(url)

  return None


def _extract_url(text: str) -> str | None:
  text = text.strip()
  match = re.search(r"https?://\S+", text)
  return match.group(0).rstrip(").,]") if match else None


def _parse_spotify(url: str) -> ParsedUrl | None:
  for link_type, pattern in SPOTIFY_PATTERNS.items():
    if pattern.search(url):
      return ParsedUrl(url=url, platform=Platform.SPOTIFY, link_type=link_type)
  return None


def _parse_soundcloud(url: str) -> ParsedUrl | None:
  if SOUNDCLOUD_SET_PATTERN.search(url):
    return ParsedUrl(url=url, platform=Platform.SOUNDCLOUD, link_type=LinkType.ALBUM)

  if SOUNDCLOUD_TRACK_PATTERN.search(url):
    return ParsedUrl(url=url, platform=Platform.SOUNDCLOUD, link_type=LinkType.TRACK)

  return None


def _is_youtube_host(host: str) -> bool:
  return any(youtube_host in host for youtube_host in YOUTUBE_HOSTS)


def _parse_youtube(url: str) -> ParsedUrl | None:
  if YOUTUBE_MUSIC_ALBUM_PATTERN.search(url):
    return ParsedUrl(url=url, platform=Platform.YOUTUBE, link_type=LinkType.ALBUM)

  if YOUTUBE_PLAYLIST_PATTERN.search(url) and "list=" in url:
    return ParsedUrl(url=url, platform=Platform.YOUTUBE, link_type=LinkType.PLAYLIST)

  if YOUTUBE_VIDEO_PATTERN.search(url):
    return ParsedUrl(url=url, platform=Platform.YOUTUBE, link_type=LinkType.TRACK)

  if "music.youtube.com" in url or "youtube.com" in url or "youtu.be" in url:
    return ParsedUrl(url=url, platform=Platform.YOUTUBE, link_type=LinkType.TRACK)

  return None
