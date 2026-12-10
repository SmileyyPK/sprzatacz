import os
import tempfile
import threading
import time
import unittest
from pathlib import Path

from sprzatacz.watcher import BackgroundWatcher, watch


def wait_for(condition, timeout: float = 5.0) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if condition():
            return True
        time.sleep(0.05)
    return condition()


class WatcherTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name).resolve()

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_watch_returns_when_stopped(self) -> None:
        stop = threading.Event()
        thread = threading.Thread(target=watch, args=(self.root, 30), kwargs={"stop": stop}, daemon=True)
        thread.start()
        time.sleep(0.3)
        stop.set()
        thread.join(5)
        self.assertFalse(thread.is_alive())

    def test_background_watcher_sorts_and_stops(self) -> None:
        (self.root / "faktura.pdf").write_text("x")
        old = self.root / "Instalatory" / "stary.dmg"
        old.parent.mkdir()
        old.write_text("x")
        past = time.time() - 100 * 86400
        os.utime(old, (past, past))

        watcher = BackgroundWatcher(self.root, None)  # None = nie usuwaj instalatorów
        watcher.start()
        try:
            self.assertTrue(wait_for(lambda: (self.root / "PDF" / "faktura.pdf").exists()))
            self.assertTrue(watcher.running)
        finally:
            watcher.stop()
        self.assertFalse(watcher.running)
        self.assertIsNone(watcher.error)
        self.assertTrue(old.exists())


if __name__ == "__main__":
    unittest.main()
