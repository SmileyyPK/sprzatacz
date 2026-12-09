"""Mapowanie rozszerzeń plików na podfoldery docelowe."""

from __future__ import annotations

from pathlib import Path
from typing import Optional

CATEGORIES: dict[str, set[str]] = {
    "PDF": {".pdf"},
    "Zdjecia": {".jpg", ".jpeg", ".png", ".gif", ".bmp", ".webp", ".heic", ".svg", ".tiff"},
    "Instalatory": {".exe", ".msi", ".dmg", ".pkg", ".deb", ".rpm", ".appimage"},
    "Archiwa": {".zip", ".rar", ".7z", ".tar", ".gz", ".bz2", ".xz"},
    "Dokumenty": {".doc", ".docx", ".odt", ".txt", ".rtf", ".xls", ".xlsx", ".ods", ".csv", ".ppt", ".pptx"},
    "Wideo": {".mp4", ".mkv", ".mov", ".avi", ".webm"},
    "Muzyka": {".mp3", ".wav", ".flac", ".ogg", ".m4a"},
    "MarkDown": {".md", ".markdown"},
}

INSTALLERS = "Instalatory"

# Pliki, które przeglądarka jeszcze pobiera — nie ruszamy ich.
PARTIAL_SUFFIXES = {".crdownload", ".part", ".download", ".tmp", ".partial"}


def category_for(path: Path) -> Optional[str]:
    """Zwraca nazwę podfolderu dla pliku albo None, jeśli typ jest nieznany."""
    suffix = path.suffix.lower()
    for name, extensions in CATEGORIES.items():
        if suffix in extensions:
            return name
    return None
