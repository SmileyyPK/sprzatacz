"""Przenoszenie plików do podfolderów według typu."""

from __future__ import annotations

import logging
import shutil
import time
from pathlib import Path
from typing import Optional

from .categories import CATEGORIES, INSTALLERS, PARTIAL_SUFFIXES, category_for

log = logging.getLogger("sprzatacz")


def unique_destination(target: Path) -> Path:
    """Jeśli plik o tej nazwie już istnieje, dokleja (1), (2)... do nazwy."""
    if not target.exists():
        return target
    counter = 1
    while True:
        candidate = target.with_name(f"{target.stem} ({counter}){target.suffix}")
        if not candidate.exists():
            return candidate
        counter += 1


def should_skip(path: Path) -> bool:
    """Pomija foldery, pliki ukryte i niedokończone pobierania."""
    return (
        not path.is_file()
        or path.name.startswith(".")
        or path.suffix.lower() in PARTIAL_SUFFIXES
    )


def sort_file(path: Path, root: Path, dry_run: bool = False) -> Optional[Path]:
    """Przenosi pojedynczy plik do właściwego podfolderu. Zwraca nową ścieżkę."""
    if should_skip(path):
        return None
    category = category_for(path)
    if category is None:
        return None

    target_dir = root / category
    destination = unique_destination(target_dir / path.name)
    if dry_run:
        log.info("[dry-run] %s -> %s/", path.name, category)
        return destination

    target_dir.mkdir(exist_ok=True)
    shutil.move(str(path), str(destination))
    log.info("Przeniesiono %s -> %s/", path.name, category)
    return destination


def sort_folder(root: Path, dry_run: bool = False) -> int:
    """Sortuje wszystkie pliki leżące bezpośrednio w folderze. Zwraca ich liczbę."""
    moved = 0
    for path in sorted(root.iterdir()):
        if path.name in CATEGORIES:
            continue
        if sort_file(path, root, dry_run) is not None:
            moved += 1
    return moved


def remove_old_installers(root: Path, max_age_days: int, dry_run: bool = False) -> int:
    """Kasuje instalatory starsze niż max_age_days (liczone od daty modyfikacji)."""
    folder = root / INSTALLERS
    if not folder.is_dir():
        return 0

    cutoff = time.time() - max_age_days * 86400
    removed = 0
    for path in folder.iterdir():
        if not path.is_file() or path.stat().st_mtime >= cutoff:
            continue
        if dry_run:
            log.info("[dry-run] Do usunięcia: stary instalator %s", path.name)
        else:
            path.unlink()
            log.info("Usunięto stary instalator %s", path.name)
        removed += 1
    return removed
