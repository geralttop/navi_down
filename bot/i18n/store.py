import json
import logging
from pathlib import Path

from bot.config import settings

logger = logging.getLogger(__name__)

DEFAULT_LANG = "ru"
SUPPORTED_LANGS = ("ru", "be", "en")
_LANG_FILE = settings.music_dir.parent / "user_languages.json"


class LanguageStore:
    def __init__(self) -> None:
        self._langs: dict[str, str] = {}
        self._load()

    def _load(self) -> None:
        if not _LANG_FILE.exists():
            return
        try:
            data = json.loads(_LANG_FILE.read_text(encoding="utf-8"))
            self._langs = {str(k): v for k, v in data.items() if v in SUPPORTED_LANGS}
        except Exception:
            logger.exception("Failed to load user languages")

    def _save(self) -> None:
        _LANG_FILE.parent.mkdir(parents=True, exist_ok=True)
        _LANG_FILE.write_text(
            json.dumps(self._langs, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    def get(self, user_id: int) -> str | None:
        return self._langs.get(str(user_id))

    def get_or_default(self, user_id: int) -> str:
        return self._langs.get(str(user_id), DEFAULT_LANG)

    def set(self, user_id: int, lang: str) -> None:
        if lang not in SUPPORTED_LANGS:
            raise ValueError(f"Unsupported language: {lang}")
        self._langs[str(user_id)] = lang
        self._save()


language_store = LanguageStore()
