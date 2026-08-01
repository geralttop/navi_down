from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    telegram_bot_token: str
    allowed_user_ids: list[int]
    spotify_client_id: str
    spotify_client_secret: str
    music_dir: Path = Path("./data/music")
    temp_dir: Path = Path("./data/temp")
    failed_tracks_file: Path = Path("./data/failed_tracks.json")
    lyrics_backlog_file: Path = Path("./data/lyrics_backlog.json")
    audio_format: str = "mp3"
    soundcloud_client_id: str | None = None
    genius_access_token: str = ""
    genius_request_timeout: int = 30
    genius_request_retries: int = 3
    download_threads: int = 4
    track_download_retries: int = 2

    @field_validator("download_threads", mode="after")
    @classmethod
    def clamp_download_threads(cls, value: int) -> int:
        return max(1, min(8, value))

    @field_validator("allowed_user_ids", mode="before")
    @classmethod
    def parse_user_ids(cls, value: str | list[int]) -> list[int]:
        if isinstance(value, list):
            return value
        return [int(uid.strip()) for uid in str(value).split(",") if uid.strip()]


settings = Settings()

settings.music_dir.mkdir(parents=True, exist_ok=True)
settings.temp_dir.mkdir(parents=True, exist_ok=True)
settings.failed_tracks_file.parent.mkdir(parents=True, exist_ok=True)
settings.lyrics_backlog_file.parent.mkdir(parents=True, exist_ok=True)
