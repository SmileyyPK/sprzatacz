"""Plan sprzątania: co zostanie przeniesione, a co trafi do kosza — do podglądu przed zgodą.

Okno aplikacji najpierw liczy plan (niczego nie ruszając), pokazuje go, a po zgodzie
wykonuje dokładnie ten plan — pliki, które od podglądu zniknęły albo się zmieniły, pomija.
Plan może obejmować kilka folderów naraz (np. Pobrane i Pulpit).
"""

from __future__ import annotations

import logging
import threading
import time
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Callable, Iterable, Optional, Union

from .categories import CATEGORIES, INSTALLERS, UNKNOWN, category_for
from .cleaner import (Options, destination_for, files_to_sort, installer_cutoff, is_old_installer, move_file,
                      should_skip, unique_destination)
from .duplicates import DuplicateFinder, same_content
from .i18n import t
from .trash import move_to_trash

log = logging.getLogger("sprzatacz")

# Kolejność kategorii w podsumowaniu (jak w categories.py, „Nieznane” na końcu).
CATEGORY_ORDER = [*CATEGORIES, UNKNOWN]

INSTALLER = "installer"
DUPLICATE = "duplicate"


@dataclass(frozen=True)
class Move:
    """Plik leżący luzem, który trafi do podfolderu (reguły albo kategorii)."""

    source: Path
    category: str  # krótka nazwa celu do podsumowania: „PDF”, „Dokumenty/Faktury”…
    destination: Path  # przewidywana ścieżka; gdy nazwa jest zajęta, dostaje (1), (2)…
    size: int = 0
    root: Optional[Path] = None

    @property
    def renamed(self) -> bool:
        return self.destination.name != self.source.name


@dataclass(frozen=True)
class Removal:
    """Plik do kosza: stary instalator albo duplikat innego pliku."""

    path: Path
    age_days: int
    size: int = 0
    reason: str = INSTALLER
    original: Optional[Path] = None  # dla duplikatu: plik, który zostaje
    root: Optional[Path] = None


@dataclass
class Plan:
    roots: list[Path]
    options: Options = field(default_factory=Options)
    cutoff: Optional[float] = None
    moves: list[Move] = field(default_factory=list)
    removals: list[Removal] = field(default_factory=list)

    @property
    def root(self) -> Path:
        return self.roots[0]

    @property
    def max_age_days(self) -> Optional[int]:
        return self.options.max_age_days

    @property
    def is_empty(self) -> bool:
        return not self.moves and not self.removals

    def counts(self) -> dict[str, int]:
        """Liczba plików do przeniesienia w każdej kategorii (tylko niepuste)."""
        return count_by_category(self.moves)

    @property
    def installers(self) -> list[Removal]:
        return [r for r in self.removals if r.reason == INSTALLER]

    @property
    def duplicates(self) -> list[Removal]:
        return [r for r in self.removals if r.reason == DUPLICATE]

    @property
    def removal_bytes(self) -> int:
        return sum(removal.size for removal in self.removals)


@dataclass
class Outcome:
    """Co faktycznie zrobiono."""

    moved: list[Move] = field(default_factory=list)  # z prawdziwą ścieżką docelową
    removed: list[Removal] = field(default_factory=list)  # przeniesione do kosza
    skipped: list[tuple[Path, str]] = field(default_factory=list)  # (plik, powód)
    created_dirs: list[Path] = field(default_factory=list)  # foldery utworzone przy przenoszeniu
    cancelled: bool = False

    def counts(self) -> dict[str, int]:
        return count_by_category(self.moved)

    @property
    def removed_bytes(self) -> int:
        return sum(removal.size for removal in self.removed)


def count_by_category(moves: list[Move]) -> dict[str, int]:
    """Ile plików trafia do każdego celu — reguły najpierw, potem kategorie w stałej kolejności, bez zer."""
    counts: dict[str, int] = {}
    for move in moves:
        if move.category not in CATEGORY_ORDER:
            counts[move.category] = counts.get(move.category, 0) + 1
    for name in CATEGORY_ORDER:
        number = sum(1 for move in moves if move.category == name)
        if number:
            counts[name] = number
    return counts


def _age_days(mtime: float, now: float) -> int:
    return max(0, int((now - mtime) // 86400))


def _unique_roots(roots: Iterable[Path]) -> list[Path]:
    result: list[Path] = []
    for root in roots:
        root = Path(root)
        if root not in result:
            result.append(root)
    return result


def make_plan(
    roots: Union[Path, Iterable[Path]],
    options: Union[Options, int, None] = 30,
    only: Optional[list[Path]] = None,
) -> Plan:
    """Liczy, co zrobiłoby sprzątanie, niczego nie ruszając.

    `options` może być też liczbą dni (dawne wywołanie make_plan(folder, 30)) albo None (bez usuwania).
    `only` ogranicza plan do podanych plików jednego folderu (pilnowanie w tle).

    Stary instalator leżący jeszcze luzem od razu trafia do kosza: sortowanie przeniosłoby go
    do Instalatory/, a usuwanie starych instalatorów zaraz potem by go wyrzuciło.
    """
    if not isinstance(options, Options):
        options = Options(max_age_days=options)
    roots = [roots] if isinstance(roots, Path) else _unique_roots(roots)
    cutoff = installer_cutoff(options.max_age_days) if options.max_age_days is not None else None
    plan = Plan(list(roots), options, cutoff)
    taken: set[Path] = set()
    finder = DuplicateFinder() if options.duplicates else None
    for root in plan.roots:
        _plan_root(plan, root, only, taken, finder)
    return plan


def _plan_root(plan: Plan, root: Path, only: Optional[list[Path]], taken: set[Path],
               finder: Optional[DuplicateFinder]) -> None:
    now = time.time()
    loose = files_to_sort(root) if only is None else [p for p in only if p.parent == root and not should_skip(p)]
    entries = []
    for path in loose:
        stat = path.stat()
        if plan.cutoff is not None and category_for(path) == INSTALLERS and is_old_installer(path, plan.cutoff):
            plan.removals.append(Removal(path, _age_days(stat.st_mtime, now), stat.st_size, root=root))
            continue
        folder, label = destination_for(path, root, plan.options)
        entries.append((path, stat, folder, label))

    duplicates: set[Path] = set()
    if finder is not None:
        # Najstarszy plik zostaje, późniejsze kopie (zwykle „nazwa (1).pdf”) idą do kosza.
        for path, stat, folder, _ in sorted(entries, key=lambda e: (e[1].st_mtime, len(e[0].name), e[0].name)):
            original = finder.original_of(path, stat.st_size, folder)
            if original is not None:
                duplicates.add(path)
                plan.removals.append(Removal(path, _age_days(stat.st_mtime, now), stat.st_size, DUPLICATE,
                                             original, root))

    for path, stat, folder, label in entries:
        if path in duplicates:
            continue
        destination = unique_destination(folder / path.name, taken)
        taken.add(destination)
        plan.moves.append(Move(path, label, destination, stat.st_size, root))

    folder = root / INSTALLERS
    if only is None and plan.cutoff is not None and folder.is_dir():
        for path in sorted(folder.iterdir()):
            if is_old_installer(path, plan.cutoff):
                stat = path.stat()
                plan.removals.append(Removal(path, _age_days(stat.st_mtime, now), stat.st_size, root=root))


def _reason(error: OSError) -> str:
    if isinstance(error, FileNotFoundError):
        return t("reason.gone")
    if isinstance(error, PermissionError):
        return t("reason.no_access")
    return error.strerror or str(error)


def _still_valid(plan: Plan, removal: Removal) -> Optional[str]:
    """None, gdy plik nadal można wyrzucić; w przeciwnym razie powód pominięcia."""
    if not removal.path.exists():
        return t("reason.gone")
    if removal.reason == DUPLICATE:
        if removal.original is None or not removal.original.is_file():
            return t("reason.original_gone")
        if not same_content(removal.path, removal.original):
            return t("reason.changed")
        return None
    if plan.cutoff is None or not is_old_installer(removal.path, plan.cutoff):
        return t("reason.changed")
    return None


def apply_plan(
    plan: Plan,
    progress: Optional[Callable[[int, int, Path], None]] = None,
    stop: Optional[threading.Event] = None,
) -> Outcome:
    """Wykonuje dokładnie to, co jest w planie — i nic więcej.

    Najpierw kosz (duplikat porównuję z oryginałem, zanim ten zmieni miejsce), potem przenoszenie.
    Błąd przy jednym pliku nie przerywa reszty. `stop` pozwala przerwać pracę po bieżącym pliku.
    """
    outcome = Outcome()
    total = len(plan.moves) + len(plan.removals)
    done = 0

    def step(path: Path) -> None:
        nonlocal done
        done += 1
        if progress is not None:
            progress(done, total, path)

    for removal in plan.removals:
        if stop is not None and stop.is_set():
            outcome.cancelled = True
            return outcome
        try:
            problem = _still_valid(plan, removal)
            if problem:
                outcome.skipped.append((removal.path, problem))
            else:
                move_to_trash(removal.path)
                key = "log.trashed_duplicate" if removal.reason == DUPLICATE else "log.trashed_installer"
                log.info(t(key, name=removal.path.name))
                outcome.removed.append(removal)
        except OSError as error:
            outcome.skipped.append((removal.path, _reason(error)))
        step(removal.path)

    for move in plan.moves:
        if stop is not None and stop.is_set():
            outcome.cancelled = True
            return outcome
        try:
            if not move.source.is_file():
                outcome.skipped.append((move.source, t("reason.gone")))
            elif should_skip(move.source):
                outcome.skipped.append((move.source, t("reason.downloading")))
            else:
                destination, created = move_file(move.source, move.destination)
                outcome.created_dirs.extend(created)
                outcome.moved.append(replace(move, destination=destination))
                log.info(t("log.moved", name=move.source.name, target=move.category))
        except OSError as error:
            outcome.skipped.append((move.source, _reason(error)))
        step(move.source)

    return outcome
