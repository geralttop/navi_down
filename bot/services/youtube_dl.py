import logging
import re
import threading
import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from bot.config import settings
from bot.models import DownloadResult, FailedTrack, TrackMetadata
from bot.services.tags import AUDIO_EXTENSIONS, read_metadata

logger = logging.getLogger(__name__)


def download_youtube_tracks(
    url: str,
    temp_dir: Path,
    progress_callback: Callable[[int, int, str], None] | None = None,
) -> DownloadResult:
    entries = _extract_entries(url)
    total = len(entries)

    if total == 1:
        entry = entries[0]
        title = entry.get("title") or "Track 1"
        if progress_callback:
            progress_callback(1, 1, title)
        meta, failed_item = _download_youtube_entry(entry, temp_dir, 1)
        tracks = [meta] if meta else []
        failed = [failed_item] if failed_item else []
        return DownloadResult(tracks=tracks, failed=failed, expected_total=1)

    return _download_youtube_parallel(entries, temp_dir, progress_callback)


def _download_youtube_parallel(
    entries: list[dict],
    temp_dir: Path,
    progress_callback: Callable[[int, int, str], None] | None,
) -> DownloadResult:
    total = len(entries)
    tracks: list[TrackMetadata] = []
    failed: list[FailedTrack] = []
    completed = 0
    progress_lock = threading.Lock()
    workers = min(settings.download_threads, total)
    items = [(entry, index) for index, entry in enumerate(entries, start=1)]

    with ThreadPoolExecutor(max_workers=workers) as executor:
        futures = {
            executor.submit(_download_youtube_entry, entry, temp_dir, index): (entry, index)
            for entry, index in items
        }
        for future in as_completed(futures):
            meta, failed_item = future.result()
            if meta is not None:
                tracks.append(meta)
            if failed_item is not None:
                failed.append(failed_item)
            if progress_callback and meta is not None:
                with progress_lock:
                    completed += 1
                    progress_callback(completed, total, meta.title)

    if not tracks and failed:
        failed.sort(key=lambda item: item.track_number)
        return DownloadResult(tracks=[], failed=failed, expected_total=total)

    tracks.sort(key=lambda track: (track.track_number or 999, track.title.lower()))
    failed.sort(key=lambda item: item.track_number)
    return DownloadResult(tracks=tracks, failed=failed, expected_total=total)


def retry_youtube_tracks(
    failed: list[FailedTrack],
    temp_dir: Path,
    progress_callback: Callable[[int, int, str], None] | None = None,
) -> DownloadResult:
    if len(failed) == 1:
        item = failed[0]
        if progress_callback:
            progress_callback(1, 1, item.title)
        entry = {
            "title": item.title,
            "url": item.source_url,
            "id": _extract_video_id(item.source_url),
        }
        meta, failed_item = _download_youtube_entry(entry, temp_dir, item.track_number)
        tracks = [meta] if meta else []
        still_failed = [failed_item] if failed_item else ([item] if meta is None else [])
        return DownloadResult(tracks=tracks, failed=still_failed, expected_total=1)

    return _retry_youtube_parallel(failed, temp_dir, progress_callback)


def _retry_youtube_parallel(
    failed: list[FailedTrack],
    temp_dir: Path,
    progress_callback: Callable[[int, int, str], None] | None,
) -> DownloadResult:
    total = len(failed)
    tracks: list[TrackMetadata] = []
    still_failed: list[FailedTrack] = []
    completed = 0
    progress_lock = threading.Lock()
    workers = min(settings.download_threads, total)

    def worker(item: FailedTrack) -> tuple[TrackMetadata | None, FailedTrack | None]:
        entry = {
            "title": item.title,
            "url": item.source_url,
            "id": _extract_video_id(item.source_url),
        }
        meta, failed_item = _download_youtube_entry(entry, temp_dir, item.track_number)
        if meta is None and failed_item is None:
            return None, item
        return meta, failed_item

    with ThreadPoolExecutor(max_workers=workers) as executor:
        futures = {executor.submit(worker, item): item for item in failed}
        for future in as_completed(futures):
            meta, failed_item = future.result()
            if meta is not None:
                tracks.append(meta)
            if failed_item is not None:
                still_failed.append(failed_item)
            if progress_callback and meta is not None:
                with progress_lock:
                    completed += 1
                    progress_callback(completed, total, meta.title)

    tracks.sort(key=lambda track: (track.track_number or 999, track.title.lower()))
    still_failed.sort(key=lambda item: item.track_number)
    return DownloadResult(tracks=tracks, failed=still_failed, expected_total=total)


def _extract_entries(url: str) -> list[dict]:
    try:
        import yt_dlp
    except ImportError as exc:
        raise ValueError("yt-dlp не установлен") from exc

    ydl_opts = {
        "quiet": True,
        "no_warnings": True,
        "extract_flat": "in_playlist",
        "skip_download": True,
    }

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
    except Exception as exc:
        raise ValueError(f"Ошибка загрузки YouTube: {exc}") from exc

    if info is None:
        raise ValueError("Не удалось получить информацию о видео")

    entries = info.get("entries")
    if entries:
        return [entry for entry in entries if entry]

    return [info]


def _download_youtube_entry(
    entry: dict,
    temp_dir: Path,
    track_number: int,
) -> tuple[TrackMetadata | None, FailedTrack | None]:
    title = entry.get("title") or f"Track {track_number}"
    video_url = entry.get("url") or entry.get("webpage_url")
    if not video_url:
        video_id = entry.get("id")
        if video_id:
            video_url = f"https://www.youtube.com/watch?v={video_id}"

    if not video_url:
        return None, FailedTrack(
            title=title,
            track_number=track_number,
            source_url="",
            error="Не удалось определить ссылку на видео",
        )

    last_error = ""
    max_retries = settings.track_download_retries
    for attempt in range(max_retries + 1):
        try:
            audio_path = _download_single_video(video_url, temp_dir, track_number, title)
            meta = read_metadata(audio_path)
            meta = _merge_youtube_metadata(meta, entry, audio_path)
            cover = _find_cover_for_track(audio_path)
            if cover:
                meta.cover_path = cover
            if meta.track_number is None:
                meta.track_number = track_number
            return meta, None
        except Exception as exc:
            last_error = str(exc)
            logger.warning(
                "YouTube track download failed (attempt %s/%s) «%s»: %s",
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
        source_url=video_url,
        error=last_error or f"Не удалось скачать «{title}»",
    )


def _download_single_video(
    video_url: str,
    temp_dir: Path,
    track_number: int,
    title: str,
) -> Path:
    import yt_dlp

    temp_dir.mkdir(parents=True, exist_ok=True)
    safe_title = _sanitize(title)
    output_template = str(temp_dir / f"{track_number:02d} - {safe_title}.%(ext)s")

    ydl_opts: dict = {
        "format": "bestaudio/best",
        "outtmpl": output_template,
        "concurrent_fragment_downloads": min(settings.download_threads, 8),
        "postprocessors": [
            {
                "key": "FFmpegExtractAudio",
                "preferredcodec": settings.audio_format,
                "preferredquality": "320",
            },
            {"key": "EmbedThumbnail"},
            {"key": "FFmpegMetadata"},
        ],
        "writethumbnail": True,
        "embedthumbnail": True,
        "quiet": True,
        "no_warnings": True,
        "ignoreerrors": False,
        "noplaylist": True,
    }

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(video_url, download=True)

    if info is None:
        raise ValueError(f"Не удалось скачать «{title}»")

    expected_stem = f"{track_number:02d} - {safe_title}"
    audio_files = _collect_audio_files(temp_dir)
    for audio_path in audio_files:
        if expected_stem in audio_path.stem or title in audio_path.stem:
            return audio_path

    if audio_files:
        return audio_files[-1]

    raise ValueError(f"Файл не был создан для «{title}»")


def _merge_youtube_metadata(meta: TrackMetadata, info: dict, audio_path: Path) -> TrackMetadata:
    title = info.get("track") or info.get("title") or meta.title or audio_path.stem
    artist = info.get("artist") or info.get("creator") or info.get("uploader") or meta.artist
    album = info.get("album") or info.get("playlist_title") or meta.album

    meta.title = title
    meta.artist = artist or meta.artist
    meta.album = album or meta.album
    meta.genre = info.get("genre") or meta.genre

    release_year = info.get("release_year")
    if release_year:
        meta.year = str(release_year)
    elif info.get("upload_date"):
        meta.year = str(info["upload_date"])[:4]

    if meta.track_number is None:
        track = info.get("track_number")
        if track:
            meta.track_number = int(str(track).split("/")[0])

    return meta


def _collect_audio_files(directory: Path) -> list[Path]:
    files = [
        path
        for path in directory.rglob("*")
        if path.is_file() and path.suffix.lower() in AUDIO_EXTENSIONS
    ]
    return sorted(files, key=lambda path: (_extract_leading_number(path.stem), path.name.lower()))


def _find_cover_for_track(audio_path: Path) -> Path | None:
    for ext in (".jpg", ".jpeg", ".png", ".webp"):
        candidate = audio_path.with_suffix(ext)
        if candidate.exists():
            return candidate
    for ext in (".jpg", ".jpeg", ".png", ".webp"):
        for candidate in audio_path.parent.glob(f"*{ext}"):
            return candidate
    return None


def _extract_leading_number(name: str) -> int:
    match = re.match(r"^(\d+)", name)
    return int(match.group(1)) if match else 999


def _extract_video_id(url: str) -> str | None:
    match = re.search(r"(?:v=|youtu\.be/)([\w-]{11})", url)
    return match.group(1) if match else None


def _sanitize(name: str) -> str:
    return re.sub(r'[<>:"/\\|?*]', "_", name).strip() or "track"
