"""Teksty okna: odmiana liczebników, rozmiary plików, skracanie nazw i ścieżek.

Same napisy (po angielsku i po polsku) są w sprzatacz/i18n.py.

Bez tkintera — łatwo to przetestować.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Optional

from ..i18n import get_language, tn


def plural(n: int, one: str, few: str, many: str) -> str:
    """Polska odmiana: 1 plik, 2 pliki, 5 plików, 22 pliki, 12 plików."""
    if n == 1:
        return one
    if 2 <= n % 10 <= 4 and not 12 <= n % 100 <= 14:
        return few
    return many


def count(n: int, one: str, few: str, many: str) -> str:
    return f"{n} {plural(n, one, few, many)}"


def files(n: int) -> str:
    """„3 files” / „3 pliki” — w języku aplikacji."""
    return tn("n.files", n)


def human_size(size: int) -> str:
    """Rozmiar: 820 KB, 12.4 MB (po angielsku) albo 12,4 MB (po polsku, z przecinkiem)."""
    value = float(size)
    for unit in ("B", "KB", "MB", "GB"):
        if value < 1000 or unit == "GB":
            break
        value /= 1024
    if unit == "B":
        return f"{int(value)} B"
    text = f"{value:.0f}" if value >= 100 else f"{value:.1f}"
    if text.endswith(".0"):
        text = text[:-2]
    if get_language() == "pl":
        text = text.replace(".", ",")
    return f"{text} {unit}"


def shorten(text: str, limit: int) -> str:
    """Skraca długą nazwę w środku, żeby zostało rozszerzenie: „bardzo_dł…ga.pdf”."""
    if len(text) <= limit:
        return text
    tail = max(6, limit // 3)
    head = limit - tail - 1
    return f"{text[:head]}…{text[-tail:]}"


def display_path(path: Path, home: Optional[Path] = None) -> str:
    """Ścieżka do pokazania: folder domowy jako ~ (np. ~/Downloads)."""
    home = home if home is not None else Path.home()
    try:
        relative = path.relative_to(home)
    except ValueError:
        return str(path)
    return "~" if str(relative) == "." else f"~{os.sep}{relative}"


def badge(path: Path) -> str:
    """Krótki napis do kwadracika przy pliku: rozszerzenie wielkimi literami (max 4 znaki)."""
    suffix = path.suffix.lstrip(".").upper()
    return suffix[:4] if suffix else "—"


def relative_folder(folder: Path, root: Path) -> str:
    """Folder docelowy względem sprzątanego folderu („Zdjecia/2026/12”) albo pełna ścieżka z ~."""
    try:
        return folder.relative_to(root).as_posix()
    except ValueError:
        return display_path(folder)
