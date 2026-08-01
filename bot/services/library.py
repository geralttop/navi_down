from pathlib import Path

from bot.config import settings
from bot.services.tags import AUDIO_EXTENSIONS, read_metadata, remove_empty_parents

LIBRARY_PAGE_SIZE = 8


def scan_library(music_dir: Path | None = None) -> tuple[list[Path], list[str]]:
    root = music_dir or settings.music_dir
    if not root.exists():
        return [], []

    paths = [
        path
        for path in root.rglob("*")
        if path.is_file() and path.suffix.lower() in AUDIO_EXTENSIONS
    ]
    paths.sort(key=lambda path: path.stat().st_mtime, reverse=True)

    labels: list[str] = []
    for path in paths:
        meta = read_metadata(path)
        label = format_track_label(meta, path)
        labels.append(label)

    return paths, labels


def format_track_label(meta, path: Path) -> str:
    label = f"{meta.artist or '?'} — {meta.title or path.stem}"
    if len(label) > 48:
        return label[:45] + "..."
    return label


def filter_library(
    paths: list[Path],
    labels: list[str],
    query: str,
) -> tuple[list[Path], list[str]]:
    needle = query.casefold().strip()
    if not needle:
        return paths, labels

    filtered_paths: list[Path] = []
    filtered_labels: list[str] = []
    for path, label in zip(paths, labels, strict=True):
        meta = read_metadata(path)
        haystack = " ".join(
            filter(
                None,
                [
                    meta.title,
                    meta.artist,
                    meta.album,
                    label,
                    path.stem,
                ],
            )
        ).casefold()
        if needle in haystack:
            filtered_paths.append(path)
            filtered_labels.append(label)

    return filtered_paths, filtered_labels


def delete_library_track(path: Path, music_dir: Path | None = None) -> None:
    root = (music_dir or settings.music_dir).resolve()
    resolved = path.resolve()
    if not resolved.exists():
        return
    if root not in resolved.parents and resolved.parent != root:
        raise ValueError("Файл находится вне библиотеки")

    parent = resolved.parent
    resolved.unlink()
    remove_empty_parents(parent, root)


def page_count(total: int, page_size: int = LIBRARY_PAGE_SIZE) -> int:
    if total == 0:
        return 0
    return (total - 1) // page_size + 1
