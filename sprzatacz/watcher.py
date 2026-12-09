"""Tryb działania w tle — reaguje na nowe pliki dzięki bibliotece watchdog."""

from __future__ import annotations

import logging
import threading
import time
from pathlib import Path

from watchdog.events import FileSystemEvent, FileSystemEventHandler
from watchdog.observers import Observer

from .cleaner import remove_old_installers, sort_file, sort_folder

log = logging.getLogger("sprzatacz")


def wait_until_stable(path: Path, checks: int = 3, interval: float = 1.0) -> bool:
    """Czeka, aż rozmiar pliku przestanie się zmieniać (pobieranie się skończyło)."""
    last_size = -1
    stable = 0
    while stable < checks:
        if not path.exists():
            return False
        size = path.stat().st_size
        stable = stable + 1 if size == last_size else 0
        last_size = size
        time.sleep(interval)
    return True


class DownloadsHandler(FileSystemEventHandler):
    def __init__(self, root: Path, dry_run: bool = False) -> None:
        self.root = root
        self.dry_run = dry_run

    def _handle(self, raw_path: str) -> None:
        path = Path(raw_path)
        # Interesują nas tylko pliki leżące bezpośrednio w obserwowanym folderze.
        if path.parent != self.root:
            return
        # Każdy plik w osobnym wątku, żeby czekanie na jeden nie blokowało innych.
        threading.Thread(target=self._process, args=(path,), daemon=True).start()

    def _process(self, path: Path) -> None:
        if wait_until_stable(path):
            sort_file(path, self.root, self.dry_run)

    def on_created(self, event: FileSystemEvent) -> None:
        if not event.is_directory:
            self._handle(event.src_path)

    def on_moved(self, event: FileSystemEvent) -> None:
        # Przeglądarki zmieniają nazwę z .crdownload/.part na docelową po pobraniu.
        if not event.is_directory:
            self._handle(event.dest_path)


def watch(root: Path, max_age_days: int, dry_run: bool = False, cleanup_every: int = 3600) -> None:
    """Sprząta od razu, a potem obserwuje folder aż do Ctrl+C."""
    sort_folder(root, dry_run)
    remove_old_installers(root, max_age_days, dry_run)

    observer = Observer()
    observer.schedule(DownloadsHandler(root, dry_run), str(root), recursive=False)
    observer.start()
    log.info("Obserwuję %s (Ctrl+C aby zakończyć)", root)

    try:
        last_cleanup = time.monotonic()
        while True:
            time.sleep(1)
            if time.monotonic() - last_cleanup >= cleanup_every:
                remove_old_installers(root, max_age_days, dry_run)
                last_cleanup = time.monotonic()
    except KeyboardInterrupt:
        log.info("Kończę pracę.")
    finally:
        observer.stop()
        observer.join()
