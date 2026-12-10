"""Data zrobienia zdjęcia: z EXIF (JPEG), a gdy jej brak — z daty modyfikacji pliku.

Własny, mały czytnik EXIF — bez Pillow. Czyta tylko początek pliku.
"""

from __future__ import annotations

import datetime as dt
import struct
from pathlib import Path
from typing import Optional

EXIF_SUFFIXES = {".jpg", ".jpeg"}
HEAD_BYTES = 256 * 1024
TAG_EXIF_IFD = 0x8769
TAG_DATETIME = 0x0132
TAG_DATETIME_ORIGINAL = 0x9003


def _parse_date(raw: bytes) -> Optional[dt.datetime]:
    text = raw.split(b"\0", 1)[0].decode("ascii", "ignore").strip()
    try:
        return dt.datetime.strptime(text[:19], "%Y:%m:%d %H:%M:%S")
    except ValueError:
        return None


def _ifd(tiff: bytes, offset: int, order: str) -> dict[int, tuple[int, int, bytes]]:
    """Wpisy katalogu IFD: tag → (typ, liczba, 4 bajty wartości/przesunięcia)."""
    entries = {}
    if offset + 2 > len(tiff):
        return entries
    (count,) = struct.unpack_from(order + "H", tiff, offset)
    for i in range(min(count, 512)):
        start = offset + 2 + i * 12
        if start + 12 > len(tiff):
            break
        tag, kind, number = struct.unpack_from(order + "HHI", tiff, start)
        entries[tag] = (kind, number, tiff[start + 8:start + 12])
    return entries


def _ascii(tiff: bytes, entry: tuple[int, int, bytes], order: str) -> bytes:
    kind, number, value = entry
    if kind != 2:
        return b""
    if number <= 4:
        return value[:number]
    (offset,) = struct.unpack(order + "I", value)
    return tiff[offset:offset + number]


def exif_date(data: bytes) -> Optional[dt.datetime]:
    """DateTimeOriginal (albo DateTime) z bajtów pliku JPEG; None, gdy nie ma."""
    if data[:2] != b"\xff\xd8":
        return None
    pos = 2
    while pos + 4 <= len(data):
        if data[pos] != 0xFF:
            return None
        marker = data[pos + 1]
        if marker in (0xD9, 0xDA):  # koniec obrazu / początek danych — EXIF już nie będzie
            return None
        (length,) = struct.unpack_from(">H", data, pos + 2)
        segment = data[pos + 4:pos + 2 + length]
        if marker == 0xE1 and segment.startswith(b"Exif\0\0"):
            return _tiff_date(segment[6:])
        pos += 2 + length
    return None


def _tiff_date(tiff: bytes) -> Optional[dt.datetime]:
    if tiff[:2] == b"II":
        order = "<"
    elif tiff[:2] == b"MM":
        order = ">"
    else:
        return None
    try:
        (ifd0,) = struct.unpack_from(order + "I", tiff, 4)
        main = _ifd(tiff, ifd0, order)
        if TAG_EXIF_IFD in main:
            (exif_offset,) = struct.unpack(order + "I", main[TAG_EXIF_IFD][2])
            exif = _ifd(tiff, exif_offset, order)
            if TAG_DATETIME_ORIGINAL in exif:
                found = _parse_date(_ascii(tiff, exif[TAG_DATETIME_ORIGINAL], order))
                if found:
                    return found
        if TAG_DATETIME in main:
            return _parse_date(_ascii(tiff, main[TAG_DATETIME], order))
    except struct.error:
        return None
    return None


def photo_date(path: Path) -> dt.datetime:
    """Kiedy zrobiono zdjęcie: EXIF dla JPEG, w pozostałych przypadkach data modyfikacji."""
    if path.suffix.lower() in EXIF_SUFFIXES:
        try:
            with path.open("rb") as handle:
                found = exif_date(handle.read(HEAD_BYTES))
            if found is not None:
                return found
        except OSError:
            pass
    return dt.datetime.fromtimestamp(path.stat().st_mtime)


def date_folder(path: Path) -> str:
    """Podfolder Rok/Miesiąc, np. „2026/12”."""
    when = photo_date(path)
    return f"{when.year:04d}/{when.month:02d}"
