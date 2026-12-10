"""Wykrywanie duplikatów: ten sam plik pobrany dwa razy (np. „plan.pdf” i „plan (1).pdf”).

Za duplikat uznaję plik o identycznej treści (ten sam rozmiar i skrót SHA-256). Skrót liczę
tylko wtedy, gdy rozmiary się zgadzają, więc zwykle nie czytam plików wcale.
"""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Optional

CHUNK = 1024 * 1024


def file_digest(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while block := handle.read(CHUNK):
            digest.update(block)
    return digest.hexdigest()


def same_content(first: Path, second: Path) -> bool:
    """Czy dwa pliki mają identyczną treść (puste pliki nigdy nie są duplikatami)."""
    try:
        size = first.stat().st_size
        if size == 0 or size != second.stat().st_size:
            return False
        return file_digest(first) == file_digest(second)
    except OSError:
        return False


class DuplicateFinder:
    """Pamięta pliki już „zachowane” i pliki leżące w folderach docelowych.

    original_of() zwraca plik o tej samej treści, który zostaje — albo None, gdy plik jest pierwszy.
    """

    def __init__(self) -> None:
        self._kept: dict[int, list[Path]] = {}
        self._folders: dict[Path, dict[int, list[Path]]] = {}
        self._digests: dict[Path, Optional[str]] = {}

    def _digest(self, path: Path) -> Optional[str]:
        if path not in self._digests:
            try:
                self._digests[path] = file_digest(path)
            except OSError:
                self._digests[path] = None
        return self._digests[path]

    def _folder(self, folder: Path) -> dict[int, list[Path]]:
        if folder not in self._folders:
            sizes: dict[int, list[Path]] = {}
            try:
                for path in sorted(folder.iterdir()):
                    if path.is_file() and not path.name.startswith("."):
                        sizes.setdefault(path.stat().st_size, []).append(path)
            except OSError:
                pass
            self._folders[folder] = sizes
        return self._folders[folder]

    def original_of(self, path: Path, size: int, folder: Path) -> Optional[Path]:
        if size == 0:
            return None
        candidates = [*self._folder(folder).get(size, []), *self._kept.get(size, [])]
        if candidates:
            digest = self._digest(path)
            for candidate in candidates:
                if candidate != path and digest is not None and self._digest(candidate) == digest:
                    return candidate
        self._kept.setdefault(size, []).append(path)
        return None
