"""Tryb działania w tle — reaguje na nowe pliki dzięki bibliotece watchdog."""

from __future__ import annotations

import logging
import threading
import time
from pathlib import Path
from typing import Optional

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
    def __init__(self, root: Path, dry_run: bool = False, stop: Optional[threading.Event] = None) -> None:
        self.root = root
        self.dry_run = dry_run
        self.stop = stop  # po zatrzymaniu nie ruszamy już plików, które jeszcze czekały

    def _handle(self, raw_path: str) -> None:
        path = Path(raw_path)
        # Interesują nas tylko pliki leżące bezpośrednio w obserwowanym folderze.
        if path.parent != self.root:
            return
        # Każdy plik w osobnym wątku, żeby czekanie na jeden nie blokowało innych.
        threading.Thread(target=self._process, args=(path,), daemon=True).start()

    def _process(self, path: Path) -> None:
        if wait_until_stable(path) and not (self.stop is not None and self.stop.is_set()):
            sort_file(path, self.root, self.dry_run)

    def on_created(self, event: FileSystemEvent) -> None:
        if not event.is_directory:
            self._handle(event.src_path)

    def on_moved(self, event: FileSystemEvent) -> None:
        # Przeglądarki zmieniają nazwę z .crdownload/.part na docelową po pobraniu.
        if not event.is_directory:
            self._handle(event.dest_path)


def watch(
    root: Path,
    max_age_days: Optional[int],
    dry_run: bool = False,
    cleanup_every: int = 3600,
    stop: Optional[threading.Event] = None,
) -> None:
    """Sprząta od razu, a potem obserwuje folder aż do Ctrl+C (albo do ustawienia `stop`).

    max_age_days=None oznacza: tylko sortuj, nie kasuj instalatorów.
    """
    sort_folder(root, dry_run)
    if max_age_days is not None:
        remove_old_installers(root, max_age_days, dry_run)

    observer = Observer()
    observer.schedule(DownloadsHandler(root, dry_run, stop), str(root), recursive=False)
    observer.start()
    if stop is None:
        log.info("Obserwuję %s (Ctrl+C aby zakończyć)", root)
    else:
        log.info("Obserwuję %s", root)

    try:
        last_cleanup = time.monotonic()
        while True:
            if stop is None:
                time.sleep(1)
            elif stop.wait(1):
                break
            if max_age_days is not None and time.monotonic() - last_cleanup >= cleanup_every:
                remove_old_installers(root, max_age_days, dry_run)
                last_cleanup = time.monotonic()
    except KeyboardInterrupt:
        log.info("Kończę pracę.")
    finally:
        observer.stop()
        observer.join()


class BackgroundWatcher:
    """watch() w osobnym wątku — dla okna aplikacji. stop() kończy obserwację."""

    def __init__(self, root: Path, max_age_days: Optional[int], cleanup_every: int = 3600) -> None:
        self.root = root
        self.max_age_days = max_age_days
        self.cleanup_every = cleanup_every
        self.error: Optional[BaseException] = None
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, name="sprzatacz-watch", daemon=True)

    def _run(self) -> None:
        try:
            watch(self.root, self.max_age_days, cleanup_every=self.cleanup_every, stop=self._stop)
        except Exception as error:  # np. folder zniknął — okno pokaże komunikat
            self.error = error
            log.error("Pilnowanie przerwane: %s", error)

    def start(self) -> None:
        self._thread.start()

    @property
    def running(self) -> bool:
        return self._thread.is_alive()

    def stop(self, timeout: float = 5.0) -> None:
        self._stop.set()
        if self._thread.is_alive():
            self._thread.join(timeout)
