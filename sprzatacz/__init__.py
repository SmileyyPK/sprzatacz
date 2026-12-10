"""Sprzątacz folderu Pobrane."""

try:  # plik dopisuje packaging/build.py na podstawie tagu wersji
    from ._build_version import VERSION as __version__
except ImportError:
    __version__ = "1.2.0"

REPO = "sprzatacz"  # github.com/SmileyyPK/<REPO>: stąd sprawdzanie aktualizacji
APP_NAME = "Sprzatacz"  # nazwa plików w Releases
