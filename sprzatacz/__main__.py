"""Uruchamianie: python -m sprzatacz [opcje]"""

from __future__ import annotations

import argparse
import logging
from pathlib import Path

from .cleaner import remove_old_installers, sort_folder


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="sprzatacz",
        description="Porządkuje folder Pobrane: sortuje pliki według typu i kasuje stare instalatory.",
    )
    parser.add_argument(
        "folder",
        nargs="?",
        type=Path,
        default=Path.home() / "Downloads",
        help="folder do sprzątania (domyślnie ~/Downloads)",
    )
    parser.add_argument(
        "--days",
        type=int,
        default=30,
        help="po ilu dniach kasować instalatory (domyślnie 30)",
    )
    parser.add_argument("--watch", action="store_true", help="działaj w tle i sprzątaj na bieżąco")
    parser.add_argument("--dry-run", action="store_true", help="tylko pokaż, co by się stało")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s  %(message)s", datefmt="%H:%M:%S")
    root = args.folder.expanduser().resolve()

    if not root.is_dir():
        raise SystemExit(f"Folder nie istnieje: {root}")

    if args.watch:
        from .watcher import watch  # watchdog potrzebny tylko w tym trybie

        watch(root, args.days, args.dry_run)
        return

    moved = sort_folder(root, args.dry_run)
    removed = remove_old_installers(root, args.days, args.dry_run)
    logging.info("Gotowe: przeniesiono %d, usunięto %d.", moved, removed)


if __name__ == "__main__":
    main()
