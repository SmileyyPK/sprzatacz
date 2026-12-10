"""Własne reguły: wzorzec nazwy pliku → folder docelowy.

Przykłady:
    faktura*.pdf  → Dokumenty/Faktury   (wzorzec z gwiazdką)
    .stl          → Druk 3D             (samo rozszerzenie)
    paragon       → Dokumenty/Paragony  (fragment nazwy)

Wielkość liter nie ma znaczenia. Folder docelowy jest liczony od sprzątanego folderu,
chyba że podasz pełną ścieżkę (np. ~/Documents/Faktury). Reguły sprawdzam po kolei,
przed zwykłymi kategoriami — wygrywa pierwsza pasująca.
"""

from __future__ import annotations

import fnmatch
from dataclasses import dataclass
from pathlib import Path, PurePath
from typing import Iterable, Optional

ARROWS = ("→", "->", "=")
GLOB_CHARS = set("*?[")


class RuleError(ValueError):
    """Niepoprawna reguła — komunikat nadaje się do pokazania w oknie."""


def _clean_target(target: str) -> str:
    target = target.strip().replace("\\", "/")
    if target.startswith("~") or PurePath(target).is_absolute() or (len(target) > 1 and target[1] == ":"):
        return target.rstrip("/") or target
    return target.strip("/")


@dataclass(frozen=True)
class Rule:
    pattern: str
    target: str

    @property
    def glob(self) -> str:
        """Wzorzec do fnmatch: „.stl” → „*.stl”, „faktura” → „*faktura*”."""
        pattern = self.pattern.strip().lower()
        if any(ch in GLOB_CHARS for ch in pattern):
            return pattern
        if pattern.startswith(".") and "." not in pattern[1:]:
            return f"*{pattern}"
        return f"*{pattern}*"

    def matches(self, name: str) -> bool:
        return fnmatch.fnmatchcase(name.lower(), self.glob)

    def folder(self, root: Path) -> Path:
        """Folder docelowy dla plików z danego folderu."""
        target = Path(self.target).expanduser()
        return target if target.is_absolute() else root / target

    @property
    def label(self) -> str:
        return self.target

    def __str__(self) -> str:
        return f"{self.pattern} → {self.target}"


def make_rule(pattern: str, target: str) -> Rule:
    """Sprawdza i porządkuje regułę; zgłasza RuleError z opisem po polsku."""
    pattern = pattern.strip()
    target = _clean_target(target)
    if not pattern or pattern in ("*", "*.*"):
        raise RuleError("Podaj wzorzec nazwy, np. faktura*.pdf albo .stl")
    if "/" in pattern or "\\" in pattern:
        raise RuleError("Wzorzec to sama nazwa pliku, bez ukośników")
    if not target:
        raise RuleError("Podaj folder docelowy, np. Dokumenty/Faktury")
    if ".." in PurePath(target).parts:
        raise RuleError("Folder docelowy nie może zawierać „..”")
    return Rule(pattern, target)


def parse_rule(text: str) -> Rule:
    """„faktura*.pdf → Dokumenty/Faktury” (także „->” albo „=”)."""
    for arrow in ARROWS:
        if arrow in text:
            pattern, target = text.split(arrow, 1)
            return make_rule(pattern, target)
    raise RuleError("Zapisz regułę jako: wzorzec → folder, np. faktura*.pdf → Dokumenty/Faktury")


def first_match(rules: Iterable[Rule], name: str) -> Optional[Rule]:
    for rule in rules:
        if rule.matches(name):
            return rule
    return None
