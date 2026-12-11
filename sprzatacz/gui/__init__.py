"""Okno aplikacji Sprzątacz (customtkinter).

Uruchamianie ze źródeł:  python -m sprzatacz.gui [folder]
customtkinter wczytujemy dopiero w run(), żeby sam import pakietu był lekki.
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional


def run(folder: Optional[Path] = None, open_settings: bool = False) -> None:
    from .app import run as run_app

    run_app(folder, open_settings=open_settings)


def apply_hub_args(args: list[str]):
    """SmileyyHub uruchamia moduły z --language en|pl (zapisujemy jak przełącznik w oknie) i --settings.
    Zwraca HubArgs: settings i pozostałe argumenty (rest)."""
    from ..hub import parse
    from ..settings import Settings

    hub = parse(args)
    if hub.language:
        settings = Settings.load()
        if settings.language != hub.language:
            settings.language = hub.language
            settings.save()
    return hub
