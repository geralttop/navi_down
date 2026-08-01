import json
import logging
import uuid
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path

from bot.config import settings
from bot.models import FailedTrack, ParsedUrl

logger = logging.getLogger(__name__)

_FAILED_FILE = settings.failed_tracks_file


@dataclass
class FailedTrackRecord:
    title: str
    track_number: int
    source_url: str
    error: str = ""


@dataclass
class FailedDownloadEntry:
    id: str
    user_id: int
    saved_at: str
    parent_url: str
    platform: str
    link_type: str
    expected_total: int
    downloaded_count: int
    tracks: list[FailedTrackRecord]


class FailedTracksStore:
    def __init__(self) -> None:
        self._entries: list[dict] = []
        self._load()

    def _load(self) -> None:
        if not _FAILED_FILE.exists():
            return
        try:
            data = json.loads(_FAILED_FILE.read_text(encoding="utf-8"))
            self._entries = data.get("entries", [])
        except Exception:
            logger.exception("Failed to load failed tracks file")

    def _save(self) -> None:
        _FAILED_FILE.parent.mkdir(parents=True, exist_ok=True)
        _FAILED_FILE.write_text(
            json.dumps({"entries": self._entries}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    def add_entry(
        self,
        *,
        user_id: int,
        parsed_url: ParsedUrl,
        expected_total: int,
        downloaded_count: int,
        failed_tracks: list[FailedTrack],
    ) -> FailedDownloadEntry:
        entry = FailedDownloadEntry(
            id=uuid.uuid4().hex[:12],
            user_id=user_id,
            saved_at=datetime.now(UTC).isoformat(),
            parent_url=parsed_url.url,
            platform=parsed_url.platform.value,
            link_type=parsed_url.link_type.value,
            expected_total=expected_total,
            downloaded_count=downloaded_count,
            tracks=[
                FailedTrackRecord(
                    title=track.title,
                    track_number=track.track_number,
                    source_url=track.source_url,
                    error=track.error,
                )
                for track in failed_tracks
            ],
        )
        self._entries.append(asdict(entry))
        self._save()
        return entry


failed_tracks_store = FailedTracksStore()
