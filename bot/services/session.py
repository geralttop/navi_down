import uuid
from pathlib import Path

from bot.models import DownloadSession, TrackMetadata


class SessionStore:
  def __init__(self) -> None:
    self._sessions: dict[int, DownloadSession] = {}

  def create(self, user_id: int, temp_dir: Path) -> DownloadSession:
    session_id = uuid.uuid4().hex[:12]
    session = DownloadSession(
        session_id=session_id,
        temp_dir=temp_dir / session_id,
        user_id=user_id,
    )
    session.temp_dir.mkdir(parents=True, exist_ok=True)
    self._sessions[user_id] = session
    return session

  def get(self, user_id: int) -> DownloadSession | None:
    return self._sessions.get(user_id)

  def clear(self, user_id: int) -> DownloadSession | None:
    return self._sessions.pop(user_id, None)

  def is_active(self, user_id: int, session_id: str) -> bool:
    session = self._sessions.get(user_id)
    return session is not None and session.session_id == session_id


sessions = SessionStore()


def apply_common_metadata(tracks: list[TrackMetadata], common: TrackMetadata) -> None:
  for track in tracks:
    track.artist = common.artist or track.artist
    track.album = common.album or track.album
    track.genre = common.genre or track.genre
    track.year = common.year or track.year
    if common.cover_path:
      track.cover_path = common.cover_path


def build_common_metadata(tracks: list[TrackMetadata]) -> TrackMetadata:
  first = tracks[0]
  return TrackMetadata(
      path=first.path,
      title=first.title,
      artist=first.artist,
      album=first.album,
      genre=first.genre,
      year=first.year,
      cover_path=first.cover_path,
  )
