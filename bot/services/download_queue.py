from bot.models import DownloadSession, ParsedUrl


def has_active_work(session: DownloadSession | None) -> bool:
    if session is None:
        return False
    if session.downloading:
        return True
    if session.tracks:
        return True
    if session.failed_tracks:
        return True
    if session.library_paths:
        return True
    return False
