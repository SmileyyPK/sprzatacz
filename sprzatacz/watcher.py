"""Tryb działania w tle — reaguje na nowe pliki dzięki bibliotece watchdog.

Te same zasady co przy zwykłym sprzątaniu (reguły, Rok/Miesiąc, duplikaty do kosza),
tylko liczone dla każdego nowego pliku osobno. Może pilnować kilku folderów naraz.
"""

from __future__ import annotations

import logging
import threading
import time
from pathlib import Path
from typing import TYPE_CHECKING, Iterable, Optional, Union

from watchdog.events import FileSystemEvent, FileSystemEventHandler
from watchdog.observers import Observer

from .cleaner import Options, remove_old_installers
from .i18n import t
from .plan import Plan, apply_plan, make_plan

if TYPE_CHECKING:
    from .history import History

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


def _options(options: Union[Options, int, None]) -> Options:
    return options if isinstance(options, Options) else Options(max_age_days=options)


def _roots(roots: Union[Path, Iterable[Path]]) -> list[Path]:
    return [roots] if isinstance(roots, Path) else list(roots)


def _log_plan(plan: Plan) -> None:
    for move in plan.moves:
        log.info("[dry-run] %s -> %s/", move.source.name, move.category)
    for removal in plan.removals:
        log.info(t("log.dry_trash", name=removal.path.name))


class DownloadsHandler(FileSystemEventHandler):
    def __init__(self, root: Path, dry_run: bool = False, stop: Optional[threading.Event] = None,
                 options: Union[Options, int, None] = None) -> None:
        self.root = root
        self.dry_run = dry_run
        self.stop = stop  # po zatrzymaniu nie ruszamy już plików, które jeszcze czekały
        # Nowy plik nigdy nie jest starym instalatorem — tu liczą się reguły i duplikaty.
        self.options = _options(options)

    def _handle(self, raw_path: str) -> None:
        path = Path(raw_path)
        # Interesują nas tylko pliki leżące bezpośrednio w obserwowanym folderze.
        if path.parent != self.root:
            return
        # Każdy plik w osobnym wątku, żeby czekanie na jeden nie blokowało innych.
        threading.Thread(target=self._process, args=(path,), daemon=True).start()

    def _process(self, path: Path) -> None:
        if not wait_until_stable(path) or (self.stop is not None and self.stop.is_set()):
            return
        try:
            plan = make_plan(self.root, self.options, only=[path])
        except OSError as error:
            log.error(t("log.check_failed", name=path.name, error=error))
            return
        if self.dry_run:
            _log_plan(plan)
        else:
            apply_plan(plan)

    def on_created(self, event: FileSystemEvent) -> None:
        if not event.is_directory:
            self._handle(event.src_path)

    def on_moved(self, event: FileSystemEvent) -> None:
        # Przeglądarki zmieniają nazwę z .crdownload/.part na docelową po pobraniu.
        if not event.is_directory:
            self._handle(event.dest_path)


def watch(
    roots: Union[Path, Iterable[Path]],
    options: Union[Options, int, None],
    dry_run: bool = False,
    cleanup_every: int = 3600,
    stop: Optional[threading.Event] = None,
    history: Optional["History"] = None,
) -> None:
    """Sprząta od razu, a potem obserwuje foldery aż do Ctrl+C (albo do ustawienia `stop`).

    `options` może być liczbą dni albo None (tylko sortuj, nie wyrzucaj instalatorów).
    Gdy podano `history`, pierwsze sprzątanie trafia do dziennika (da się je cofnąć).
    """
    roots = _roots(roots)
    options = _options(options)
    plan = make_plan(roots, options)
    if dry_run:
        _log_plan(plan)
    elif not plan.is_empty:
        outcome = apply_plan(plan, stop=stop)
        if history is not None:
            from .history import Record

            history.add(Record.from_outcome(outcome))

    observer = Observer()
    for root in roots:
        observer.schedule(DownloadsHandler(root, dry_run, stop, options), str(root), recursive=False)
    observer.start()
    where = ", ".join(str(root) for root in roots)
    if stop is None:
        log.info(t("log.watching_ctrl_c", where=where))
    else:
        log.info(t("log.watching", where=where))

    try:
        last_cleanup = time.monotonic()
        while True:
            if stop is None:
                time.sleep(1)
            elif stop.wait(1):
                break
            if options.max_age_days is not None and time.monotonic() - last_cleanup >= cleanup_every:
                for root in roots:
                    try:
                        remove_old_installers(root, options.max_age_days, dry_run)
                    except OSError as error:
                        log.error(t("log.installers_failed", root=root, error=error))
                last_cleanup = time.monotonic()
    except KeyboardInterrupt:
        log.info(t("log.stopping"))
    finally:
        observer.stop()
        observer.join()


class BackgroundWatcher:
    """watch() w osobnym wątku — dla okna aplikacji. stop() kończy obserwację."""

    def __init__(self, roots: Union[Path, Iterable[Path]], options: Union[Options, int, None],
                 cleanup_every: int = 3600, history: Optional["History"] = None) -> None:
        self.roots = _roots(roots)
        self.options = _options(options)
        self.cleanup_every = cleanup_every
        self.history = history
        self.error: Optional[BaseException] = None
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, name="sprzatacz-watch", daemon=True)

    def _run(self) -> None:
        try:
            watch(self.roots, self.options, cleanup_every=self.cleanup_every, stop=self._stop,
                  history=self.history)
        except Exception as error:  # np. folder zniknął — okno pokaże komunikat
            self.error = error
            log.error(t("log.watch_stopped", error=error))

    def start(self) -> None:
        self._thread.start()

    @property
    def running(self) -> bool:
        return self._thread.is_alive()

    def stop(self, timeout: float = 5.0) -> None:
        self._stop.set()
        if self._thread.is_alive():
            self._thread.join(timeout)
