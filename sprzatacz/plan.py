"""Plan sprzątania: co zostanie przeniesione, a co usunięte — do podglądu przed zgodą.

Okno aplikacji najpierw liczy plan (niczego nie ruszając), pokazuje go, a po zgodzie
wykonuje dokładnie ten plan — pliki, które od podglądu zniknęły albo się zmieniły, pomija.
Reguły (kategorie, pomijanie plików, wiek instalatorów) pochodzą z cleaner.py.
"""

from __future__ import annotations

import logging
import threading
import time
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Callable, Optional

from .categories import CATEGORIES, INSTALLERS, UNKNOWN, category_for
from .cleaner import files_to_sort, installer_cutoff, is_old_installer, sort_file, unique_destination

log = logging.getLogger("sprzatacz")

# Kolejność kategorii w podsumowaniu (jak w categories.py, „Nieznane” na końcu).
CATEGORY_ORDER = [*CATEGORIES, UNKNOWN]


@dataclass(frozen=True)
class Move:
    """Plik leżący luzem, który trafi do podfolderu swojej kategorii."""

    source: Path
    category: str
    destination: Path  # przewidywana ścieżka; gdy nazwa jest zajęta, dostaje (1), (2)…
    size: int = 0

    @property
    def renamed(self) -> bool:
        return self.destination.name != self.source.name


@dataclass(frozen=True)
class Removal:
    """Stary instalator do usunięcia (z Instalatory/ albo leżący jeszcze luzem)."""

    path: Path
    age_days: int
    size: int = 0


@dataclass
class Plan:
    root: Path
    max_age_days: Optional[int]  # None = nie usuwamy instalatorów
    cutoff: Optional[float] = None
    moves: list[Move] = field(default_factory=list)
    removals: list[Removal] = field(default_factory=list)

    @property
    def is_empty(self) -> bool:
        return not self.moves and not self.removals

    def counts(self) -> dict[str, int]:
        """Liczba plików do przeniesienia w każdej kategorii (tylko niepuste)."""
        return count_by_category(self.moves)

    @property
    def removal_bytes(self) -> int:
        return sum(removal.size for removal in self.removals)


@dataclass
class Outcome:
    """Co faktycznie zrobiono."""

    moved: list[Move] = field(default_factory=list)  # z prawdziwą ścieżką docelową
    removed: list[Removal] = field(default_factory=list)
    skipped: list[tuple[Path, str]] = field(default_factory=list)  # (plik, powód)
    cancelled: bool = False

    def counts(self) -> dict[str, int]:
        return count_by_category(self.moved)

    @property
    def removed_bytes(self) -> int:
        return sum(removal.size for removal in self.removed)


def count_by_category(moves: list[Move]) -> dict[str, int]:
    """Ile plików trafia do każdej kategorii — w stałej kolejności, bez zer."""
    counts = {name: 0 for name in CATEGORY_ORDER}
    for move in moves:
        counts[move.category] = counts.get(move.category, 0) + 1
    return {name: count for name, count in counts.items() if count}


def _age_days(mtime: float, now: float) -> int:
    return max(0, int((now - mtime) // 86400))


def make_plan(root: Path, max_age_days: Optional[int] = 30) -> Plan:
    """Liczy, co zrobiłoby sprzątanie (sort_folder + remove_old_installers), niczego nie ruszając.

    Stary instalator leżący jeszcze luzem od razu trafia do usunięć: sort_folder przeniósłby
    go do Instalatory/, a remove_old_installers zaraz potem by go skasował. Dzięki temu podgląd
    pokazuje wszystko, co zniknie.
    """
    now = time.time()
    cutoff = installer_cutoff(max_age_days) if max_age_days is not None else None
    plan = Plan(root, max_age_days, cutoff)
    taken: set[Path] = set()

    for path in files_to_sort(root):
        stat = path.stat()
        category = category_for(path)
        if cutoff is not None and category == INSTALLERS and is_old_installer(path, cutoff):
            plan.removals.append(Removal(path, _age_days(stat.st_mtime, now), stat.st_size))
            continue
        destination = unique_destination(root / category / path.name, taken)
        taken.add(destination)
        plan.moves.append(Move(path, category, destination, stat.st_size))

    folder = root / INSTALLERS
    if cutoff is not None and folder.is_dir():
        for path in sorted(folder.iterdir()):
            if is_old_installer(path, cutoff):
                stat = path.stat()
                plan.removals.append(Removal(path, _age_days(stat.st_mtime, now), stat.st_size))
    return plan


def _reason(error: OSError) -> str:
    if isinstance(error, FileNotFoundError):
        return "plik zniknął"
    if isinstance(error, PermissionError):
        return "brak dostępu"
    return error.strerror or str(error)


def apply_plan(
    plan: Plan,
    progress: Optional[Callable[[int, int, Path], None]] = None,
    stop: Optional[threading.Event] = None,
) -> Outcome:
    """Wykonuje dokładnie to, co jest w planie — i nic więcej.

    Najpierw przenosi pliki, potem usuwa stare instalatory (jak wersja w terminalu).
    Instalator usuwamy tylko wtedy, gdy nadal istnieje i nadal jest stary; błąd przy jednym
    pliku nie przerywa reszty. `stop` pozwala przerwać pracę po bieżącym pliku.
    """
    outcome = Outcome()
    total = len(plan.moves) + len(plan.removals)
    done = 0

    def step(path: Path) -> None:
        nonlocal done
        done += 1
        if progress is not None:
            progress(done, total, path)

    for move in plan.moves:
        if stop is not None and stop.is_set():
            outcome.cancelled = True
            return outcome
        try:
            if not move.source.is_file():
                outcome.skipped.append((move.source, "plik zniknął"))
            else:
                destination = sort_file(move.source, plan.root)
                if destination is None:
                    outcome.skipped.append((move.source, "plik jest jeszcze pobierany"))
                else:
                    outcome.moved.append(replace(move, destination=destination))
        except OSError as error:
            outcome.skipped.append((move.source, _reason(error)))
        step(move.source)

    for removal in plan.removals:
        if stop is not None and stop.is_set():
            outcome.cancelled = True
            return outcome
        try:
            if not removal.path.exists():
                outcome.skipped.append((removal.path, "plik zniknął"))
            elif plan.cutoff is None or not is_old_installer(removal.path, plan.cutoff):
                outcome.skipped.append((removal.path, "plik zmienił się od podglądu"))
            else:
                removal.path.unlink()
                log.info("Usunięto stary instalator %s", removal.path.name)
                outcome.removed.append(removal)
        except OSError as error:
            outcome.skipped.append((removal.path, _reason(error)))
        step(removal.path)

    return outcome
