import os
import tempfile
import time
import unittest
from pathlib import Path

from sprzatacz.categories import category_for
from sprzatacz.cleaner import remove_old_installers, sort_folder, unique_destination
from tests.helpers import FakeTrash


class CleanerTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name) / "Pobrane"
        self.root.mkdir()
        self.trash = FakeTrash(Path(self._tmp.name) / "Kosz").start()

    def tearDown(self) -> None:
        self.trash.stop()
        self._tmp.cleanup()

    def touch(self, relative: str, age_days: float = 0) -> Path:
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("x")
        if age_days:
            past = time.time() - age_days * 86400
            os.utime(path, (past, past))
        return path

    def test_category_for(self) -> None:
        self.assertEqual(category_for(Path("a.PDF")), "PDF")
        self.assertEqual(category_for(Path("b.jpeg")), "Zdjecia")
        self.assertEqual(category_for(Path("c.dmg")), "Instalatory")
        self.assertEqual(category_for(Path("d.zip")), "Archiwa")
        self.assertEqual(category_for(Path("notatki.md")), "MarkDown")
        self.assertEqual(category_for(Path("e.xyz")), "Nieznane")
        self.assertEqual(category_for(Path("bez_rozszerzenia")), "Nieznane")

    def test_sort_folder_moves_files(self) -> None:
        self.touch("faktura.pdf")
        self.touch("kot.png")
        self.touch("setup.exe")
        self.touch("paczka.zip")
        self.touch("dziwny.xyz")
        self.touch("film.mp4.crdownload")

        self.assertEqual(sort_folder(self.root), 5)
        self.assertTrue((self.root / "PDF" / "faktura.pdf").exists())
        self.assertTrue((self.root / "Zdjecia" / "kot.png").exists())
        self.assertTrue((self.root / "Instalatory" / "setup.exe").exists())
        self.assertTrue((self.root / "Archiwa" / "paczka.zip").exists())
        self.assertTrue((self.root / "Nieznane" / "dziwny.xyz").exists())
        self.assertTrue((self.root / "film.mp4.crdownload").exists())

    def test_name_conflict_gets_suffix(self) -> None:
        self.touch("PDF/plan.pdf")
        self.touch("plan.pdf")
        sort_folder(self.root)
        self.assertTrue((self.root / "PDF" / "plan (1).pdf").exists())
        self.assertEqual(unique_destination(self.root / "PDF" / "plan.pdf").name, "plan (2).pdf")

    def test_dry_run_changes_nothing(self) -> None:
        self.touch("faktura.pdf")
        self.touch("Instalatory/stary.dmg", age_days=100)
        self.assertEqual(sort_folder(self.root, dry_run=True), 1)
        self.assertEqual(remove_old_installers(self.root, 30, dry_run=True), 1)
        self.assertTrue((self.root / "faktura.pdf").exists())
        self.assertTrue((self.root / "Instalatory" / "stary.dmg").exists())

    def test_remove_old_installers(self) -> None:
        self.touch("Instalatory/stary.dmg", age_days=45)
        self.touch("Instalatory/nowy.dmg", age_days=2)
        self.assertEqual(remove_old_installers(self.root, 30), 1)
        self.assertFalse((self.root / "Instalatory" / "stary.dmg").exists())
        self.assertTrue((self.root / "Instalatory" / "nowy.dmg").exists())
        self.assertEqual(self.trash.names, ["stary.dmg"])  # w koszu, da się odzyskać


if __name__ == "__main__":
    unittest.main()
