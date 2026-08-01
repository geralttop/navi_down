import logging
import re
import subprocess
import threading
import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any

from curl_cffi.requests.exceptions import DNSError
from soundcloud import SoundCloud
from soundcloud.exceptions import ClientIDGenerationError
from soundcloud.resource.playlist import AlbumPlaylist, BasicAlbumPlaylist
from soundcloud.resource.track import BasicTrack, Track

from bot.config import settings
from bot.models import DownloadResult, FailedTrack, TrackMetadata
from bot.services.tags import read_metadata

logger = logging.getLogger(__name__)


def download_soundcloud_tracks(
    url: str,
    temp_dir: Path,
    progress_callback: Callable[[int, int, str], None] | None = None,
) -> DownloadResult:
    client = _create_soundcloud_client()
    resolved = client.resolve(url)
    if resolved is None:
        raise ValueError("Ссылка SoundCloud не найдена")

    if isinstance(resolved, (Track, BasicTrack)):
        track_items = [(1, resolved, None)]
    elif isinstance(resolved, (AlbumPlaylist, BasicAlbumPlaylist)):
        track_items = [
            (index, track, resolved)
            for index, track in enumerate(resolved.tracks, start=1)
        ]
    else:
        raise ValueError("Неподдерживаемый тип ссылки SoundCloud")

    total = len(track_items)
    if total == 1:
        meta, failed = _download_one_track(track_items[0], temp_dir, progress_callback, 1, total)
        tracks = [meta] if meta else []
        failed_list = [failed] if failed else []
        return DownloadResult(tracks=tracks, failed=failed_list, expected_total=total)

    results: list[TrackMetadata] = []
    failed_tracks: list[FailedTrack] = []
    completed = 0
    progress_lock = threading.Lock()
    workers = min(settings.download_threads, total)

    with ThreadPoolExecutor(max_workers=workers) as executor:
        futures = {
            executor.submit(_download_one_track, item, temp_dir, None, 0, total): item
            for item in track_items
        }
        for future in as_completed(futures):
            meta, failed = future.result()
            if meta is not None:
                results.append(meta)
            if failed is not None:
                failed_tracks.append(failed)
            if progress_callback and meta is not None:
                with progress_lock:
                    completed += 1
                    progress_callback(completed, total, meta.title)

    if not results and failed_tracks:
        failed_tracks.sort(key=lambda item: item.track_number)
        return DownloadResult(tracks=[], failed=failed_tracks, expected_total=total)

    results.sort(key=lambda track: track.track_number or 999)
    failed_tracks.sort(key=lambda item: item.track_number)
    return DownloadResult(tracks=results, failed=failed_tracks, expected_total=total)


def retry_soundcloud_tracks(
    failed: list[FailedTrack],
    temp_dir: Path,
    progress_callback: Callable[[int, int, str], None] | None = None,
) -> DownloadResult:
    client = _create_soundcloud_client()
    tracks: list[TrackMetadata] = []
    still_failed: list[FailedTrack] = []
    total = len(failed)

    for index, item in enumerate(failed, start=1):
        if progress_callback:
            progress_callback(index, total, item.title)

        try:
            resolved = client.resolve(item.source_url)
        except Exception as exc:
            logger.warning("Failed to resolve SoundCloud track «%s»: %s", item.title, exc)
            still_failed.append(
                FailedTrack(
                    title=item.title,
                    track_number=item.track_number,
                    source_url=item.source_url,
                    error=str(exc),
                )
            )
            continue

        if not isinstance(resolved, (Track, BasicTrack)):
            still_failed.append(item)
            continue

        track_item = (item.track_number, resolved, None)
        meta, failed_item = _download_one_track(track_item, temp_dir, None, index, total)
        if meta is not None:
            tracks.append(meta)
        elif failed_item is not None:
            still_failed.append(failed_item)
        else:
            still_failed.append(item)

    tracks.sort(key=lambda track: track.track_number or 999)
    return DownloadResult(tracks=tracks, failed=still_failed, expected_total=total)


def _download_one_track(
    item: tuple[int, Any, AlbumPlaylist | BasicAlbumPlaylist | None],
    temp_dir: Path,
    progress_callback: Callable[[int, int, str], None] | None,
    index: int,
    total: int,
) -> tuple[TrackMetadata | None, FailedTrack | None]:
    track_number, track_item, playlist = item
    title = getattr(track_item, "title", None) or f"Track {track_number}"
    source_url = getattr(track_item, "permalink_url", "") or ""

    last_error = ""
    max_retries = settings.track_download_retries
    for attempt in range(max_retries + 1):
        try:
            client = _create_soundcloud_client()
            track = _ensure_full_track(client, track_item)
            if track is None:
                last_error = "Не удалось получить данные трека"
                break

            title = track.title or title
            source_url = track.permalink_url or source_url

            if progress_callback and total == 1:
                progress_callback(index, total, title)

            output_path = temp_dir / f"{track_number:02d} - {_sanitize(title)}.mp3"
            _download_track_audio(client, track, output_path)
            cover_path = _download_cover(client, track, temp_dir)
            return _track_to_metadata(track, output_path, track_number, playlist, cover_path), None
        except Exception as exc:
            last_error = str(exc)
            logger.warning(
                "SoundCloud track download failed (attempt %s/%s) «%s»: %s",
                attempt + 1,
                max_retries + 1,
                title,
                exc,
            )
            if attempt < max_retries:
                time.sleep(1.5 * (attempt + 1))

    return None, FailedTrack(
        title=title,
        track_number=track_number,
        source_url=source_url,
        error=last_error or f"Не удалось скачать «{title}»",
    )


def _create_soundcloud_client() -> SoundCloud:
    if settings.soundcloud_client_id:
        return SoundCloud(client_id=settings.soundcloud_client_id)

    try:
        return SoundCloud()
    except (ClientIDGenerationError, DNSError, OSError) as exc:
        raise ValueError(
            "Не удалось получить SoundCloud client id. "
            "Добавь SOUNDCLOUD_CLIENT_ID в .env "
            "(получить на хосте: python -c "
            "\"from soundcloud import SoundCloud; print(SoundCloud().client_id)\")"
        ) from exc


def _ensure_full_track(client: SoundCloud, track: Any) -> BasicTrack | Track | None:
    if isinstance(track, (Track, BasicTrack)) and hasattr(track, "media"):
        return track
    track_id = getattr(track, "id", None)
    if track_id is None:
        return None
    return client.get_track(track_id)


def _download_track_audio(client: SoundCloud, track: BasicTrack | Track, output_path: Path) -> None:
    stream_url, is_hls = _get_stream_url(client, track)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    if is_hls:
        _convert_with_ffmpeg(stream_url, output_path)
        return

    response = client._session.get(stream_url, allow_redirects=True)
    response.raise_for_status()
    output_path.write_bytes(response.content)


def _get_stream_url(client: SoundCloud, track: BasicTrack | Track) -> tuple[str, bool]:
    progressive_url = None
    hls_url = None

    for transcoding in track.media.transcodings:
        if transcoding.snipped or "/preview/" in transcoding.url:
            continue

        protocol = transcoding.format.protocol
        if protocol == "progressive" and progressive_url is None:
            progressive_url = _resolve_transcoding_url(client, transcoding.url)
        elif protocol == "hls" and hls_url is None and "mp3" in transcoding.preset:
            hls_url = _resolve_transcoding_url(client, transcoding.url)

    if progressive_url:
        return progressive_url, False
    if hls_url:
        return hls_url, True

    raise ValueError(f"Нет доступного аудио для «{track.title}»")


def _resolve_transcoding_url(client: SoundCloud, api_url: str) -> str:
    response = client._session.get(api_url, params={"client_id": client.client_id})
    response.raise_for_status()
    data = response.json()
    stream_url = data.get("url")
    if not stream_url:
        raise ValueError("SoundCloud не вернул ссылку на аудио")
    return stream_url


def _convert_with_ffmpeg(input_url: str, output_path: Path) -> None:
    result = subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-loglevel",
            "error",
            "-i",
            input_url,
            "-codec:a",
            "libmp3lame",
            "-b:a",
            "320k",
            str(output_path),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or "ffmpeg conversion failed")


def _download_cover(client: SoundCloud, track: BasicTrack | Track, temp_dir: Path) -> Path | None:
    artwork_url = track.artwork_url
    if not artwork_url:
        return None

    artwork_url = artwork_url.replace("-large", "-t500x500")
    cover_path = temp_dir / f"cover_{track.id}.jpg"
    try:
        response = client._session.get(artwork_url)
        response.raise_for_status()
        cover_path.write_bytes(response.content)
        return cover_path
    except Exception:
        logger.debug("Failed to download cover for track %s", track.id)
        return None


def _track_to_metadata(
    track: BasicTrack | Track,
    output_path: Path,
    track_number: int,
    playlist: AlbumPlaylist | BasicAlbumPlaylist | None,
    cover_path: Path | None,
) -> TrackMetadata:
    artist = track.user.username if hasattr(track, "user") and track.user else ""
    album = playlist.title if playlist else ""
    year = ""
    if track.release_date:
        year = track.release_date[:4]
    elif track.display_date:
        year = str(track.display_date)[:4]

    meta = read_metadata(output_path)
    meta.path = output_path
    meta.title = track.title or meta.title
    meta.artist = artist or meta.artist
    meta.album = album or meta.album
    meta.genre = track.genre or meta.genre
    meta.year = year or meta.year
    meta.track_number = track_number
    meta.cover_path = cover_path
    return meta


def _sanitize(name: str) -> str:
    return re.sub(r'[<>:"/\\|?*]', "_", name).strip() or "track"
