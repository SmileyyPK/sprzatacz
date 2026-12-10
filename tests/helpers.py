"""Wspólne pomocniki testów: udawany kosz zamiast prawdziwego."""

import shutil
from pathlib import Path
from unittest import mock


class FakeTrash:
    """Podmienia send2trash: pliki trafiają do folderu `folder` zamiast do kosza systemu."""

    def __init__(self, folder: Path) -> None:
        self.folder = folder
        self.folder.mkdir(parents=True, exist_ok=True)
        self.items: list[Path] = []
        self._patch = mock.patch("sprzatacz.trash._send2trash", self._trash)

    def _trash(self, path: str) -> None:
        source = Path(path)
        target = self.folder / f"{len(self.items)}-{source.name}"
        shutil.move(path, target)
        self.items.append(source)

    @property
    def names(self) -> list[str]:
        return [p.name for p in self.items]

    def start(self) -> "FakeTrash":
        self._patch.start()
        return self

    def stop(self) -> None:
        self._patch.stop()
