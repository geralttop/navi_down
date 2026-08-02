from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path


class Platform(str, Enum):
    SPOTIFY = "spotify"
    SOUNDCLOUD = "soundcloud"
    YOUTUBE = "youtube"


class LinkType(str, Enum):
    TRACK = "track"
    ALBUM = "album"
    PLAYLIST = "playlist"


@dataclass
class ParsedUrl:
    url: str
    platform: Platform
    link_type: LinkType


@dataclass
class LyricsCandidate:
    genius_id: str
    title: str
    score: int


@dataclass
class TrackMetadata:
    path: Path
    title: str = ""
    artist: str = ""
    album: str = ""
    genre: str = ""
    year: str = ""
    track_number: int | None = None
    cover_path: Path | None = None
    lyrics: str = ""
    lyrics_source: str = ""


@dataclass
class FailedTrack:
    title: str
    track_number: int
    source_url: str
    error: str = ""


@dataclass
class DownloadResult:
    tracks: list[TrackMetadata]
    failed: list[FailedTrack]
    expected_total: int = 0


@dataclass
class DownloadSession:
    session_id: str
    temp_dir: Path
    user_id: int = 0
    tracks: list[TrackMetadata] = field(default_factory=list)
    current_index: int = 0
    album_mode: bool = False
    per_track_mode: bool = False
    common_metadata: TrackMetadata | None = None
    status_message_id: int | None = None
    card_message_id: int | None = None
    edit_mode: bool = False
    library_paths: list[Path] = field(default_factory=list)
    library_labels: list[str] = field(default_factory=list)
    library_page: int = 0
    library_search_query: str = ""
    lyrics_overwrite_mode: str | None = None
    lyrics_no_confirm: bool = False
    lyrics_pending_index: int | None = None
    lyrics_candidates: list[LyricsCandidate] = field(default_factory=list)
    lyrics_batch_stats: dict[str, int] = field(default_factory=dict)
    lyrics_progress_message_id: int | None = None
    lyrics_progress_chat_id: int | None = None
    failed_tracks: list[FailedTrack] = field(default_factory=list)
    parsed_url: ParsedUrl | None = None
    expected_track_count: int = 0
    downloading: bool = False
