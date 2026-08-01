import logging
import re
import shutil
from pathlib import Path

from mutagen import File as MutagenFile
from mutagen.easyid3 import EasyID3
from mutagen.flac import FLAC, Picture
from mutagen.id3 import APIC, ID3, ID3NoHeaderError, USLT

from bot.models import TrackMetadata

logger = logging.getLogger(__name__)

AUDIO_EXTENSIONS = {".mp3", ".flac", ".ogg", ".m4a", ".opus", ".wav"}


def read_metadata(path: Path) -> TrackMetadata:
  meta = TrackMetadata(path=path)

  try:
    audio = MutagenFile(path, easy=True)
    if audio is None:
      meta.title = path.stem
      return meta

    tags = audio.tags or {}
    meta.title = _first(tags.get("title")) or path.stem
    meta.artist = _first(tags.get("artist"))
    meta.album = _first(tags.get("album"))
    meta.genre = _first(tags.get("genre"))
    meta.year = _first(tags.get("date")) or _first(tags.get("year"))
    track_num = _first(tags.get("tracknumber"))
    if track_num:
      meta.track_number = int(re.split(r"[/\\s]", track_num)[0])

    lyrics = _read_lyrics(path)
    if lyrics:
      meta.lyrics = lyrics
      meta.lyrics_source = "file"
  except Exception:
    logger.exception("Failed to read metadata from %s", path)
    meta.title = path.stem

  return meta


def write_metadata(meta: TrackMetadata) -> None:
  path = meta.path
  suffix = path.suffix.lower()

  if suffix == ".mp3":
    _write_mp3(meta)
  elif suffix == ".flac":
    _write_flac(meta)
  else:
    _write_generic(meta)


def _write_mp3(meta: TrackMetadata) -> None:
  try:
    audio = EasyID3(meta.path)
  except ID3NoHeaderError:
    audio = EasyID3()
    audio.save(meta.path)
    audio = EasyID3(meta.path)

  if meta.title:
    audio["title"] = meta.title
  if meta.artist:
    audio["artist"] = meta.artist
  if meta.album:
    audio["album"] = meta.album
  if meta.genre:
    audio["genre"] = meta.genre
  if meta.year:
    audio["date"] = meta.year
  if meta.track_number is not None:
    audio["tracknumber"] = str(meta.track_number)
  audio.save(meta.path)

  if meta.cover_path and meta.cover_path.exists():
    _embed_mp3_cover(meta.path, meta.cover_path)

  if meta.lyrics:
    _embed_mp3_lyrics(meta.path, meta.lyrics)


def _embed_mp3_cover(audio_path: Path, cover_path: Path) -> None:
  cover_data = cover_path.read_bytes()
  mime = "image/jpeg" if cover_path.suffix.lower() in {".jpg", ".jpeg"} else "image/png"

  try:
    id3 = ID3(audio_path)
  except ID3NoHeaderError:
    id3 = ID3()

  id3.delall("APIC")
  id3.add(
      APIC(
          encoding=3,
          mime=mime,
          type=3,
          desc="Cover",
          data=cover_data,
      )
  )
  id3.save(audio_path)


def _embed_mp3_lyrics(audio_path: Path, lyrics: str) -> None:
  try:
    id3 = ID3(audio_path)
  except ID3NoHeaderError:
    id3 = ID3()

  id3.delall("USLT")
  id3.add(USLT(encoding=3, lang="rus", desc="", text=lyrics))
  id3.save(audio_path)


def _read_lyrics(path: Path) -> str:
  suffix = path.suffix.lower()
  try:
    if suffix == ".mp3":
      try:
        id3 = ID3(path)
      except ID3NoHeaderError:
        return ""
      for tag in id3.getall("USLT"):
        if tag.text:
          return str(tag.text)
      return ""

    audio = MutagenFile(path, easy=True)
    if audio and audio.tags:
      return _first(audio.tags.get("lyrics"))
  except Exception:
    logger.debug("Failed to read lyrics from %s", path, exc_info=True)
  return ""


def _write_flac(meta: TrackMetadata) -> None:
  audio = FLAC(meta.path)
  if meta.title:
    audio["title"] = meta.title
  if meta.artist:
    audio["artist"] = meta.artist
  if meta.album:
    audio["album"] = meta.album
  if meta.genre:
    audio["genre"] = meta.genre
  if meta.year:
    audio["date"] = meta.year
  if meta.track_number is not None:
    audio["tracknumber"] = str(meta.track_number)

  if meta.cover_path and meta.cover_path.exists():
    cover_data = meta.cover_path.read_bytes()
    mime = "image/jpeg" if meta.cover_path.suffix.lower() in {".jpg", ".jpeg"} else "image/png"
    audio.clear_pictures()
    audio.add_picture(Picture(type=3, mime=mime, desc="Cover", data=cover_data))

  if meta.lyrics:
    audio["lyrics"] = meta.lyrics

  audio.save()


def _write_generic(meta: TrackMetadata) -> None:
  audio = MutagenFile(meta.path, easy=True)
  if audio is None:
    return

  if not audio.tags:
    audio.add_tags()

  tags = audio.tags
  if meta.title:
    tags["title"] = meta.title
  if meta.artist:
    tags["artist"] = meta.artist
  if meta.album:
    tags["album"] = meta.album
  if meta.genre:
    tags["genre"] = meta.genre
  if meta.year:
    tags["date"] = meta.year
  if meta.track_number is not None:
    tags["tracknumber"] = str(meta.track_number)
  if meta.lyrics:
    tags["lyrics"] = meta.lyrics

  audio.save()


def save_to_library(meta: TrackMetadata, music_dir: Path) -> Path:
  dest_path = _compute_library_path(meta, music_dir)
  dest_path.parent.mkdir(parents=True, exist_ok=True)

  counter = 1
  while dest_path.exists():
    title = _sanitize(meta.title or meta.path.stem)
    dest_path = dest_path.parent / (
        f"{meta.track_number:02d} - {title} ({counter}){meta.path.suffix}"
        if meta.track_number is not None
        else f"{title} ({counter}){meta.path.suffix}"
    )
    counter += 1

  shutil.move(str(meta.path), str(dest_path))
  return dest_path


def update_in_library(meta: TrackMetadata, music_dir: Path) -> Path:
  dest_path = _compute_library_path(meta, music_dir)
  current_path = meta.path.resolve()

  if dest_path.resolve() == current_path:
    return meta.path

  dest_path.parent.mkdir(parents=True, exist_ok=True)

  counter = 1
  candidate = dest_path
  while candidate.exists() and candidate.resolve() != current_path:
    title = _sanitize(meta.title or meta.path.stem)
    candidate = dest_path.parent / (
        f"{meta.track_number:02d} - {title} ({counter}){meta.path.suffix}"
        if meta.track_number is not None
        else f"{title} ({counter}){meta.path.suffix}"
    )
    counter += 1

  shutil.move(str(meta.path), str(candidate))
  meta.path = candidate
  _remove_empty_parents(current_path.parent, music_dir.resolve())
  return candidate


def _compute_library_path(meta: TrackMetadata, music_dir: Path) -> Path:
  artist = _sanitize(meta.artist or "Unknown Artist")
  album = _sanitize(meta.album or "Unknown Album")
  title = _sanitize(meta.title or meta.path.stem)

  dest_dir = music_dir / artist / album
  if meta.track_number is not None:
    filename = f"{meta.track_number:02d} - {title}{meta.path.suffix}"
  else:
    filename = f"{title}{meta.path.suffix}"

  return dest_dir / filename


def _remove_empty_parents(directory: Path, root: Path) -> None:
  directory = directory.resolve()
  root = root.resolve()
  while directory != root and directory.is_dir() and not any(directory.iterdir()):
    parent = directory.parent
    directory.rmdir()
    directory = parent


def remove_empty_parents(directory: Path, root: Path) -> None:
  _remove_empty_parents(directory, root)


def cleanup_temp(temp_dir: Path) -> None:
  if temp_dir.exists():
    shutil.rmtree(temp_dir, ignore_errors=True)


def _sanitize(name: str) -> str:
  return re.sub(r'[<>:"/\\|?*]', "_", name).strip() or "Unknown"


def _first(value: str | list[str] | None) -> str:
  if value is None:
    return ""
  if isinstance(value, list):
    return value[0] if value else ""
  return str(value)
