"""Kosz systemowy zamiast trwałego kasowania (biblioteka send2trash).

Pliki usunięte przez Sprzątacza da się odzyskać z Kosza (macOS) albo Kosza systemu Windows.
Testy podmieniają `_send2trash`, żeby nie zaśmiecać prawdziwego kosza.
"""

from __future__ import annotations

import logging
from pathlib import Path

from send2trash import send2trash as _send2trash

log = logging.getLogger("sprzatacz")


def move_to_trash(path: Path) -> None:
    """Przenosi plik do kosza. Błąd (np. brak dostępu) zgłasza jako OSError."""
    try:
        _send2trash(str(path))
    except OSError:
        raise
    except Exception as error:  # send2trash zgłasza własne wyjątki (np. TrashPermissionError)
        raise OSError(str(error)) from error
