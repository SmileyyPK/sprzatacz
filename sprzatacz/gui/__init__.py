"""Okno aplikacji Sprzątacz (customtkinter).

Uruchamianie ze źródeł:  python -m sprzatacz.gui [folder]
customtkinter wczytujemy dopiero w run(), żeby sam import pakietu był lekki.
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional


def run(folder: Optional[Path] = None) -> None:
    from .app import run as run_app

    run_app(folder)
