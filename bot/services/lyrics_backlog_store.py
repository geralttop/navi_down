import json
import logging
import uuid
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path

from bot.config import settings

logger = logging.getLogger(__name__)

_BACKLOG_FILE = settings.lyrics_backlog_file


@dataclass
class LyricsBacklogEntry:
    id: str
    user_id: int
    added_at: str
    library_path: str
    title: str
    artist: str
    album: str
    track_number: int | None
    source: str


class LyricsBacklogStore:
    def __init__(self) -> None:
        self._entries: list[dict] = []
        self._load()

    def _load(self) -> None:
        if not _BACKLOG_FILE.exists():
            return
        try:
            data = json.loads(_BACKLOG_FILE.read_text(encoding="utf-8"))
            self._entries = data.get("entries", [])
        except Exception:
            logger.exception("Failed to load lyrics backlog file")

    def _save(self) -> None:
        _BACKLOG_FILE.parent.mkdir(parents=True, exist_ok=True)
        _BACKLOG_FILE.write_text(
            json.dumps({"entries": self._entries}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    def known_paths(self) -> set[str]:
        return {entry["library_path"] for entry in self._entries}

    def add_entries(
        self,
        *,
        user_id: int,
        items: list[dict],
        source: str,
    ) -> int:
        known = self.known_paths()
        added = 0
        now = datetime.now(UTC).isoformat()

        for item in items:
            library_path = item["library_path"]
            if library_path in known:
                continue
            self._entries.append(
                asdict(
                    LyricsBacklogEntry(
                        id=uuid.uuid4().hex[:12],
                        user_id=user_id,
                        added_at=now,
                        library_path=library_path,
                        title=item.get("title", ""),
                        artist=item.get("artist", ""),
                        album=item.get("album", ""),
                        track_number=item.get("track_number"),
                        source=source,
                    )
                )
            )
            known.add(library_path)
            added += 1

        if added:
            self._save()
        return added


lyrics_backlog_store = LyricsBacklogStore()


def library_relative_path(path: Path, music_dir: Path | None = None) -> str:
    root = (music_dir or settings.music_dir).resolve()
    return str(path.resolve().relative_to(root))
