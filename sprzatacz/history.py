"""Dziennik sprzątań: dokąd trafił każdy plik — żeby dało się cofnąć całe sprzątanie.

Każde sprzątanie (przycisk „Posprzątaj” albo `python -m sprzatacz`) zapisuje wpis:
skąd → dokąd przeniesiono pliki, co trafiło do kosza i jakie foldery powstały.
„Cofnij” przenosi pliki z powrotem i usuwa puste foldery, które sprzątanie utworzyło.
Plików z kosza nie wyciągam — system nie daje do tego wspólnego sposobu; dziennik mówi, ile ich jest.

Plik: config_dir()/history.json (ostatnie MAX_RECORDS sprzątań).
"""

from __future__ import annotations

import json
import shutil
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Callable, Optional

from .cleaner import unique_destination
from .i18n import t
from .plan import Outcome

MAX_RECORDS = 20
# Pliki, które system dokłada sam (Finder, Eksplorator) — nie blokują usunięcia pustego folderu.
SYSTEM_JUNK = {".DS_Store", "Thumbs.db", "desktop.ini"}


@dataclass
class Record:
    when: float
    moves: list = field(default_factory=list)  # [[skąd, dokąd], …]
    trashed: list = field(default_factory=list)  # ścieżki plików wyrzuconych do kosza
    created_dirs: list = field(default_factory=list)  # foldery utworzone przy przenoszeniu

    @property
    def is_empty(self) -> bool:
        return not self.moves and not self.trashed

    @classmethod
    def from_outcome(cls, outcome: Outcome, when: Optional[float] = None) -> "Record":
        return cls(
            when=time.time() if when is None else when,
            moves=[[str(m.source), str(m.destination)] for m in outcome.moved],
            trashed=[str(r.path) for r in outcome.removed],
            created_dirs=[str(d) for d in outcome.created_dirs],
        )

    @classmethod
    def from_dict(cls, data: dict) -> Optional["Record"]:
        try:
            return cls(
                when=float(data.get("when", 0)),
                moves=[[str(a), str(b)] for a, b in data.get("moves", [])],
                trashed=[str(p) for p in data.get("trashed", [])],
                created_dirs=[str(p) for p in data.get("created_dirs", [])],
            )
        except (TypeError, ValueError, AttributeError):
            return None


@dataclass
class UndoOutcome:
    restored: list[Path] = field(default_factory=list)  # pliki z powrotem na miejscu
    renamed: int = 0  # wróciły pod inną nazwą, bo stara była zajęta
    skipped: list[tuple[Path, str]] = field(default_factory=list)
    trashed: int = 0  # pliki, które czekają w koszu
    removed_dirs: list[Path] = field(default_factory=list)


class History:
    def __init__(self, path: Optional[Path] = None) -> None:
        if path is None:
            from .settings import config_dir

            path = config_dir() / "history.json"
        self.path = path

    def records(self) -> list[Record]:
        try:
            data = json.loads(self.path.read_text("utf-8"))
        except (OSError, ValueError):
            return []
        if not isinstance(data, list):
            return []
        return [r for r in (Record.from_dict(d) for d in data if isinstance(d, dict)) if r is not None]

    def last(self) -> Optional[Record]:
        records = self.records()
        return records[-1] if records else None

    def _write(self, records: list[Record]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps([asdict(r) for r in records[-MAX_RECORDS:]], ensure_ascii=False, indent=1),
                       "utf-8")
        tmp.replace(self.path)

    def add(self, record: Record) -> bool:
        """Dopisuje sprzątanie (puste pomija). False, gdy nie udało się zapisać."""
        if record.is_empty:
            return True
        try:
            self._write([*self.records(), record])
        except OSError:
            return False
        return True

    def pop(self) -> Optional[Record]:
        records = self.records()
        if not records:
            return None
        record = records.pop()
        try:
            self._write(records)
        except OSError:
            pass
        return record


def _remove_if_empty(folder: Path) -> bool:
    try:
        children = list(folder.iterdir())
        if any(child.name not in SYSTEM_JUNK for child in children):
            return False
        for child in children:
            child.unlink()
        folder.rmdir()
        return True
    except OSError:
        return False


def undo(record: Record, progress: Optional[Callable[[int, int, Path], None]] = None) -> UndoOutcome:
    """Przenosi pliki z powrotem (od ostatniego) i sprząta puste foldery utworzone przez sprzątanie."""
    outcome = UndoOutcome(trashed=len(record.trashed))
    total = len(record.moves)
    for done, (source_text, destination_text) in enumerate(reversed(record.moves), start=1):
        source, destination = Path(source_text), Path(destination_text)
        try:
            if not destination.is_file():
                outcome.skipped.append((destination, t("reason.moved_away")))
            else:
                target = unique_destination(source)
                if target != source:
                    outcome.renamed += 1
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(destination), str(target))
                outcome.restored.append(target)
        except OSError as error:
            outcome.skipped.append((destination, error.strerror or str(error)))
        if progress is not None:
            progress(done, total, source)

    # Najgłębsze foldery najpierw (Zdjecia/2026/12, potem Zdjecia/2026, potem Zdjecia).
    for folder_text in sorted(record.created_dirs, key=lambda p: len(Path(p).parts), reverse=True):
        folder = Path(folder_text)
        if folder.is_dir() and _remove_if_empty(folder):
            outcome.removed_dirs.append(folder)
    return outcome
