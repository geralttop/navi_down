import asyncio
import logging
import re
import threading
import time
from collections.abc import Callable
from pathlib import Path
from typing import TypeVar

from bot.config import settings
from bot.models import DownloadResult, FailedTrack, ParsedUrl, Platform, TrackMetadata
from bot.services.tags import AUDIO_EXTENSIONS, read_metadata

logger = logging.getLogger(__name__)

_spotdl_lock = threading.Lock()
_spotdl_loop = asyncio.new_event_loop()
_spotdl_client = None

T = TypeVar("T")


class DownloadError(Exception):
  pass


def _spotdl_settings(temp_dir: Path) -> dict:
  return {
      "output": str(temp_dir),
      "format": settings.audio_format,
      "bitrate": "320k",
      "threads": settings.download_threads,
  }


def _run_with_progress_polling(
    temp_dir: Path,
    total: int,
    progress_callback: Callable[[int, int, str], None] | None,
    label: str,
    action: Callable[[], T],
) -> T:
  if not progress_callback or total <= 1:
    return action()

  stop = threading.Event()

  def poll() -> None:
    while not stop.wait(1.0):
      done = len(_collect_audio_files(temp_dir))
      if done > 0:
        progress_callback(min(done, total), total, label)

  poller = threading.Thread(target=poll, daemon=True)
  poller.start()
  try:
    return action()
  finally:
    stop.set()


async def download_tracks(
    parsed: ParsedUrl,
    temp_dir: Path,
    progress_callback: Callable[[int, int, str], None] | None = None,
) -> DownloadResult:
  temp_dir.mkdir(parents=True, exist_ok=True)

  if parsed.platform == Platform.SPOTIFY:
    return await asyncio.to_thread(
        _download_spotify,
        parsed.url,
        temp_dir,
        progress_callback,
    )

  if parsed.platform == Platform.YOUTUBE:
    return await asyncio.to_thread(
        _download_youtube,
        parsed.url,
        temp_dir,
        progress_callback,
    )

  return await asyncio.to_thread(
      _download_soundcloud,
      parsed.url,
      temp_dir,
      progress_callback,
  )


async def retry_failed_tracks(
    parsed: ParsedUrl,
    temp_dir: Path,
    failed: list[FailedTrack],
    progress_callback: Callable[[int, int, str], None] | None = None,
) -> DownloadResult:
  if not failed:
    return DownloadResult(tracks=[], failed=[], expected_total=0)

  temp_dir.mkdir(parents=True, exist_ok=True)

  if parsed.platform == Platform.SPOTIFY:
    return await asyncio.to_thread(
        _retry_spotify_tracks,
        failed,
        temp_dir,
        progress_callback,
    )

  if parsed.platform == Platform.YOUTUBE:
    return await asyncio.to_thread(
        _retry_youtube_tracks,
        failed,
        temp_dir,
        progress_callback,
    )

  return await asyncio.to_thread(
      _retry_soundcloud_tracks,
      failed,
      temp_dir,
      progress_callback,
  )


def _get_spotdl(temp_dir: Path):
  global _spotdl_client

  dl_settings = _spotdl_settings(temp_dir)

  if _spotdl_client is None:
    from spotdl import Spotdl

    _spotdl_client = Spotdl(
        client_id=settings.spotify_client_id,
        client_secret=settings.spotify_client_secret,
        user_auth=False,
        loop=_spotdl_loop,
        downloader_settings=dl_settings,
    )
  else:
    _spotdl_client.downloader.settings.update(dl_settings)

  return _spotdl_client


def _split_spotify_results(
    results: list[tuple],
) -> tuple[list[TrackMetadata], list[tuple[FailedTrack, object]]]:
  tracks: list[TrackMetadata] = []
  pending: list[tuple[FailedTrack, object]] = []

  for index, (song, file_path) in enumerate(results, start=1):
    if file_path is None:
      pending.append((
          FailedTrack(
              title=song.name,
              track_number=song.track_number or index,
              source_url=song.url,
              error=f"Не удалось скачать «{song.name}»",
          ),
          song,
      ))
      continue
    tracks.append(_spotify_song_to_metadata(song, Path(file_path)))

  return tracks, pending


def _retry_spotify_pending(
    pending: list[tuple[FailedTrack, object]],
    temp_dir: Path,
    progress_callback: Callable[[int, int, str], None] | None,
) -> tuple[list[TrackMetadata], list[FailedTrack]]:
  if not pending:
    return [], []

  tracks: list[TrackMetadata] = []
  still_failed: list[FailedTrack] = []
  total = len(pending)

  with _spotdl_lock:
    spotdl = _get_spotdl(temp_dir)
    for index, (item, song) in enumerate(pending, start=1):
      title = item.title
      if progress_callback:
        progress_callback(index, total, title)

      if song is None:
        try:
          songs = spotdl.search([item.source_url])
        except Exception as exc:
          logger.warning("Failed to resolve Spotify track «%s»: %s", title, exc)
          still_failed.append(
              FailedTrack(
                  title=item.title,
                  track_number=item.track_number,
                  source_url=item.source_url,
                  error=str(exc),
              )
          )
          continue
        if not songs:
          still_failed.append(item)
          continue
        song = songs[0]

      file_path = _download_spotify_song_with_retry(spotdl, song, temp_dir)
      if file_path is None:
        still_failed.append(item)
        continue
      tracks.append(_spotify_song_to_metadata(song, file_path))

  return tracks, still_failed


def _download_spotify_batch(
    songs,
    temp_dir: Path,
    progress_callback: Callable[[int, int, str], None] | None,
) -> DownloadResult:
  total = len(songs)

  def download_all() -> list[tuple]:
    with _spotdl_lock:
      spotdl = _get_spotdl(temp_dir)
      try:
        return spotdl.download_songs(songs)
      except Exception as exc:
        logger.exception("Failed to download Spotify album batch")
        raise DownloadError(f"Ошибка загрузки: {exc}") from exc

  if progress_callback:
    progress_callback(1, total, songs[0].name)

  results = _run_with_progress_polling(
      temp_dir,
      total,
      progress_callback,
      songs[0].name,
      download_all,
  )

  if progress_callback:
    progress_callback(total, total, songs[-1].name)

  tracks, pending = _split_spotify_results(results)
  if pending:
    retried, still_failed = _retry_spotify_pending(pending, temp_dir, None)
    tracks.extend(retried)
  else:
    still_failed = []

  tracks.sort(key=lambda track: (track.track_number or 999, track.title.lower()))
  still_failed.sort(key=lambda item: item.track_number)
  return DownloadResult(tracks=tracks, failed=still_failed, expected_total=total)


def _download_spotify_song_with_retry(spotdl, song, temp_dir: Path) -> Path | None:
  max_retries = settings.track_download_retries
  for attempt in range(max_retries + 1):
    try:
      results = spotdl.download_songs([song])
      _, file_path = results[0]
      if file_path is not None:
        return Path(file_path)
    except Exception as exc:
      logger.warning(
          "Spotify track download failed (attempt %s/%s) «%s»: %s",
          attempt + 1,
          settings.track_download_retries + 1,
          song.name,
          exc,
      )
    if attempt < settings.track_download_retries:
      time.sleep(1.5 * (attempt + 1))
  return None


def _spotify_song_to_metadata(song, file_path: Path) -> TrackMetadata:
  meta = read_metadata(file_path)
  if not meta.title:
    meta.title = song.name
  if not meta.artist and song.artists:
    meta.artist = ", ".join(song.artists)
  if not meta.album and song.album_name:
    meta.album = song.album_name
  if meta.track_number is None and song.track_number:
    meta.track_number = song.track_number
  return meta


def _download_spotify(
    url: str,
    temp_dir: Path,
    progress_callback: Callable[[int, int, str], None] | None,
) -> DownloadResult:
  try:
    from spotdl.types.song import Song
  except ImportError as exc:
    raise DownloadError("spotdl не установлен") from exc

  asyncio.set_event_loop(_spotdl_loop)

  with _spotdl_lock:
    spotdl = _get_spotdl(temp_dir)

    try:
      songs: list[Song] = spotdl.search([url])
    except Exception as exc:
      raise DownloadError(f"Не удалось найти треки в Spotify: {exc}") from exc

    if not songs:
      raise DownloadError("По ссылке не найдено треков")

    if len(songs) == 1:
      song = songs[0]
      if progress_callback:
        progress_callback(1, 1, song.name)
      file_path = _download_spotify_song_with_retry(spotdl, song, temp_dir)
      if file_path is None:
        return DownloadResult(
            tracks=[],
            failed=[
                FailedTrack(
                    title=song.name,
                    track_number=song.track_number or 1,
                    source_url=song.url,
                    error=f"Не удалось скачать «{song.name}»",
                )
            ],
            expected_total=1,
        )
      return DownloadResult(
          tracks=[_spotify_song_to_metadata(song, file_path)],
          failed=[],
          expected_total=1,
      )

  return _download_spotify_batch(songs, temp_dir, progress_callback)


def _retry_spotify_tracks(
    failed: list[FailedTrack],
    temp_dir: Path,
    progress_callback: Callable[[int, int, str], None] | None,
) -> DownloadResult:
  asyncio.set_event_loop(_spotdl_loop)
  pending = [(item, None) for item in failed]
  tracks, still_failed = _retry_spotify_pending(pending, temp_dir, progress_callback)
  tracks.sort(key=lambda track: (track.track_number or 999, track.title.lower()))
  still_failed.sort(key=lambda item: item.track_number)
  return DownloadResult(tracks=tracks, failed=still_failed, expected_total=len(failed))


def _download_soundcloud(
    url: str,
    temp_dir: Path,
    progress_callback: Callable[[int, int, str], None] | None,
) -> DownloadResult:
  from bot.services.soundcloud_dl import download_soundcloud_tracks

  try:
    return download_soundcloud_tracks(url, temp_dir, progress_callback)
  except Exception as exc:
    raise DownloadError(f"Ошибка загрузки SoundCloud: {exc}") from exc


def _retry_soundcloud_tracks(
    failed: list[FailedTrack],
    temp_dir: Path,
    progress_callback: Callable[[int, int, str], None] | None,
) -> DownloadResult:
  from bot.services.soundcloud_dl import retry_soundcloud_tracks

  return retry_soundcloud_tracks(failed, temp_dir, progress_callback)


def _download_youtube(
    url: str,
    temp_dir: Path,
    progress_callback: Callable[[int, int, str], None] | None,
) -> DownloadResult:
  from bot.services.youtube_dl import download_youtube_tracks

  try:
    return download_youtube_tracks(url, temp_dir, progress_callback)
  except Exception as exc:
    raise DownloadError(f"Ошибка загрузки YouTube: {exc}") from exc


def _retry_youtube_tracks(
    failed: list[FailedTrack],
    temp_dir: Path,
    progress_callback: Callable[[int, int, str], None] | None,
) -> DownloadResult:
  from bot.services.youtube_dl import retry_youtube_tracks

  return retry_youtube_tracks(failed, temp_dir, progress_callback)


def _collect_audio_files(directory: Path) -> list[Path]:
  files = [
      path
      for path in directory.rglob("*")
      if path.is_file() and path.suffix.lower() in AUDIO_EXTENSIONS
  ]
  return sorted(files, key=lambda p: (_extract_leading_number(p.stem), p.name.lower()))


def _extract_leading_number(name: str) -> int:
  match = re.match(r"^(\d+)", name)
  return int(match.group(1)) if match else 999
