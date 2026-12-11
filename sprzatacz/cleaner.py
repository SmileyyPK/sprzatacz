"""Przenoszenie plików do podfolderów: najpierw własne reguły, potem kategorie według typu."""

from __future__ import annotations

import logging
import shutil
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Collection, Optional

from .categories import CATEGORIES, INSTALLERS, PARTIAL_SUFFIXES, UNKNOWN, category_for
from .i18n import t
from .photos import date_folder
from .rules import Rule, first_match
from .trash import move_to_trash

log = logging.getLogger("sprzatacz")

PHOTOS = "Zdjecia"


@dataclass(frozen=True)
class Options:
    """Jak sprzątać. max_age_days=None: nie usuwaj starych instalatorów."""

    max_age_days: Optional[int] = 30
    rules: tuple[Rule, ...] = ()
    photos_by_date: bool = False  # Zdjecia/Rok/Miesiąc
    duplicates: bool = False      # drugie kopie tych samych plików do kosza


def unique_destination(target: Path, taken: Collection[Path] = ()) -> Path:
    """Jeśli plik o tej nazwie już istnieje, dokleja (1), (2)... do nazwy.

    `taken` to nazwy zarezerwowane wcześniej w tym samym podglądzie (plików jeszcze nie ma).
    """
    if not target.exists() and target not in taken:
        return target
    counter = 1
    while True:
        candidate = target.with_name(f"{target.stem} ({counter}){target.suffix}")
        if not candidate.exists() and candidate not in taken:
            return candidate
        counter += 1


def should_skip(path: Path) -> bool:
    """Pomija foldery, pliki ukryte i niedokończone pobierania."""
    return (
        not path.is_file()
        or path.name.startswith(".")
        or path.suffix.lower() in PARTIAL_SUFFIXES
    )


def destination_for(path: Path, root: Path, options: Optional[Options] = None) -> tuple[Path, str]:
    """Folder docelowy i jego krótka nazwa (do podsumowania): reguła, kategoria, Rok/Miesiąc."""
    options = options or Options()
    rule = first_match(options.rules, path.name)
    if rule is not None:
        return rule.folder(root), rule.label
    category = category_for(path)
    if category == PHOTOS and options.photos_by_date:
        return root / PHOTOS / date_folder(path), category
    return root / category, category


def created_parents(folder: Path) -> list[Path]:
    """Foldery, które trzeba będzie utworzyć, żeby istniał `folder` (od najwyższego)."""
    missing = []
    while not folder.exists() and folder.parent != folder:
        missing.append(folder)
        folder = folder.parent
    return list(reversed(missing))


def move_file(source: Path, destination: Path) -> tuple[Path, list[Path]]:
    """Przenosi plik (nazwa zajęta → (1), (2)…). Zwraca prawdziwy cel i utworzone foldery."""
    destination = unique_destination(destination)
    created = created_parents(destination.parent)
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(source), str(destination))
    return destination, created


def sort_file(path: Path, root: Path, dry_run: bool = False, options: Optional[Options] = None) -> Optional[Path]:
    """Przenosi pojedynczy plik do właściwego podfolderu. Zwraca nową ścieżkę."""
    if should_skip(path):
        return None
    folder, label = destination_for(path, root, options)
    if dry_run:
        log.info("[dry-run] %s -> %s/", path.name, label)
        return unique_destination(folder / path.name)
    destination, _ = move_file(path, folder / path.name)
    log.info(t("log.moved", name=path.name, target=label))
    return destination


def files_to_sort(root: Path) -> list[Path]:
    """Pliki leżące luzem w folderze (alfabetycznie), które sort_folder przeniesie."""
    return [
        path
        for path in sorted(root.iterdir())
        if path.name not in CATEGORIES and path.name != UNKNOWN and not should_skip(path)
    ]


def sort_folder(root: Path, dry_run: bool = False, options: Optional[Options] = None) -> int:
    """Sortuje wszystkie pliki leżące bezpośrednio w folderze. Zwraca ich liczbę."""
    moved = 0
    for path in files_to_sort(root):
        if sort_file(path, root, dry_run, options) is not None:
            moved += 1
    return moved


def installer_cutoff(max_age_days: int) -> float:
    """Chwila graniczna: instalatory zmienione wcześniej uznajemy za stare."""
    return time.time() - max_age_days * 86400


def is_old_installer(path: Path, cutoff: float) -> bool:
    """Zwykły (nie ukryty) plik zmieniony przed chwilą graniczną."""
    return path.is_file() and not path.name.startswith(".") and path.stat().st_mtime < cutoff


def old_installers(root: Path, max_age_days: int) -> list[Path]:
    """Pliki w podfolderze Instalatory starsze niż max_age_days (liczone od daty modyfikacji)."""
    folder = root / INSTALLERS
    if not folder.is_dir():
        return []
    cutoff = installer_cutoff(max_age_days)
    return [path for path in sorted(folder.iterdir()) if is_old_installer(path, cutoff)]


def remove_old_installers(root: Path, max_age_days: int, dry_run: bool = False) -> int:
    """Przenosi do kosza instalatory starsze niż max_age_days (liczone od daty modyfikacji)."""
    removed = 0
    for path in old_installers(root, max_age_days):
        if dry_run:
            log.info(t("log.dry_trash_installer", name=path.name))
        else:
            move_to_trash(path)
            log.info(t("log.trashed_installer", name=path.name))
        removed += 1
    return removed
