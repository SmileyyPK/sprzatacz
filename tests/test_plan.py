import os
import shutil
import tempfile
import threading
import time
import unittest
from pathlib import Path

from sprzatacz.cleaner import old_installers, remove_old_installers, sort_folder
from sprzatacz.plan import apply_plan, make_plan
from tests.helpers import FakeTrash


class PlanTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name) / "Pobrane"
        self.root.mkdir()
        self.trash = FakeTrash(Path(self._tmp.name) / "Kosz").start()

    def tearDown(self) -> None:
        self.trash.stop()
        self._tmp.cleanup()

    def touch(self, relative: str, age_days: float = 0, root: Path = None) -> Path:
        path = (root or self.root) / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("x")
        if age_days:
            past = time.time() - age_days * 86400
            os.utime(path, (past, past))
        return path

    def tree(self, root: Path) -> set:
        return {str(p.relative_to(root)) for p in root.rglob("*") if p.is_file()}

    def test_plan_changes_nothing(self) -> None:
        self.touch("faktura.pdf")
        self.touch("Instalatory/stary.dmg", age_days=100)
        before = self.tree(self.root)
        plan = make_plan(self.root, 30)
        self.assertEqual(len(plan.moves), 1)
        self.assertEqual(len(plan.removals), 1)
        self.assertEqual(self.tree(self.root), before)

    def test_moves_and_counts(self) -> None:
        for name in ("a.pdf", "b.pdf", "kot.png", "paczka.zip", "dziwny.xyz", ".ukryty", "film.mp4.part"):
            self.touch(name)
        plan = make_plan(self.root, 30)
        self.assertEqual({m.source.name: m.category for m in plan.moves},
                         {"a.pdf": "PDF", "b.pdf": "PDF", "kot.png": "Zdjecia", "paczka.zip": "Archiwa",
                          "dziwny.xyz": "Nieznane"})
        # Kolejność jak w categories.py, „Nieznane” na końcu.
        self.assertEqual(list(plan.counts().items()),
                         [("PDF", 2), ("Zdjecia", 1), ("Archiwa", 1), ("Nieznane", 1)])
        self.assertFalse(plan.is_empty)

    def test_empty_plan(self) -> None:
        self.touch("PDF/faktura.pdf")
        self.touch("Instalatory/nowy.dmg", age_days=2)
        self.assertTrue(make_plan(self.root, 30).is_empty)

    def test_old_installer_lying_loose_is_shown_as_removal(self) -> None:
        # Wersja w terminalu przeniosłaby go do Instalatory/ i zaraz skasowała — podgląd musi to pokazać.
        self.touch("Zoom.pkg", age_days=60)
        self.touch("Figma.dmg", age_days=2)
        plan = make_plan(self.root, 30)
        self.assertEqual([r.path.name for r in plan.removals], ["Zoom.pkg"])
        self.assertEqual(plan.removals[0].age_days, 60)
        self.assertEqual([m.source.name for m in plan.moves], ["Figma.dmg"])

    def test_no_removals_when_deleting_is_off(self) -> None:
        self.touch("Zoom.pkg", age_days=60)
        self.touch("Instalatory/stary.dmg", age_days=100)
        plan = make_plan(self.root, None)
        self.assertEqual(plan.removals, [])
        self.assertEqual([(m.source.name, m.category) for m in plan.moves], [("Zoom.pkg", "Instalatory")])

    def test_hidden_files_in_installers_are_kept(self) -> None:
        self.touch("Instalatory/.DS_Store", age_days=100)
        self.touch("Instalatory/stary.dmg", age_days=100)
        self.assertEqual([p.name for p in old_installers(self.root, 30)], ["stary.dmg"])
        self.assertEqual(remove_old_installers(self.root, 30), 1)
        self.assertTrue((self.root / "Instalatory" / ".DS_Store").exists())

    def test_predicted_names_do_not_collide(self) -> None:
        self.touch("PDF/plan.pdf")
        self.touch("plan.pdf")
        self.touch("plan (1).pdf")
        plan = make_plan(self.root, 30)
        destinations = [m.destination.name for m in plan.moves]
        self.assertEqual(len(set(destinations)), 2)
        self.assertNotIn("plan.pdf", destinations)
        self.assertTrue(all(m.renamed for m in plan.moves if m.source.name == "plan.pdf"))

    def test_apply_gives_same_result_as_terminal_version(self) -> None:
        for name, age in (("faktura.pdf", 0), ("kot.png", 0), ("Zoom.pkg", 60), ("Figma.dmg", 2),
                          ("Instalatory/stary.dmg", 90), ("Instalatory/nowy.pkg", 3), ("PDF/plan.pdf", 0),
                          ("plan.pdf", 0), ("notatki.md", 0), ("bez_rozszerzenia", 0)):
            self.touch(name, age)
        copy = Path(self._tmp.name) / "kopia"
        shutil.copytree(self.root, copy)

        outcome = apply_plan(make_plan(self.root, 30))
        sort_folder(copy)
        remove_old_installers(copy, 30)

        self.assertEqual(self.tree(self.root), self.tree(copy))
        self.assertEqual(len(outcome.removed), 2)
        self.assertEqual(len(outcome.moved), 6)
        self.assertEqual(outcome.skipped, [])
        self.assertTrue((self.root / "PDF" / "plan (1).pdf").exists())
        self.assertIn("Zoom.pkg", self.trash.names)  # do kosza, nie skasowane na zawsze

    def test_apply_does_only_what_was_previewed(self) -> None:
        self.touch("faktura.pdf")
        self.touch("Instalatory/stary.dmg", age_days=100)
        plan = make_plan(self.root, 30)

        self.touch("nowy-po-podgladzie.pdf")  # pojawił się po podglądzie — zostaje na miejscu
        os.utime(self.root / "Instalatory" / "stary.dmg")  # zmieniony po podglądzie — już nie jest stary
        outcome = apply_plan(plan)

        self.assertTrue((self.root / "PDF" / "faktura.pdf").exists())
        self.assertTrue((self.root / "nowy-po-podgladzie.pdf").exists())
        self.assertTrue((self.root / "Instalatory" / "stary.dmg").exists())
        self.assertEqual(outcome.removed, [])
        self.assertEqual(len(outcome.skipped), 1)

    def test_apply_skips_vanished_files_and_continues(self) -> None:
        gone = self.touch("zniknie.pdf")
        self.touch("zostanie.pdf")
        self.touch("Instalatory/stary.dmg", age_days=100)
        plan = make_plan(self.root, 30)
        gone.unlink()
        (self.root / "Instalatory" / "stary.dmg").unlink()

        progress = []
        outcome = apply_plan(plan, progress=lambda done, total, path: progress.append((done, total)))
        self.assertEqual([m.source.name for m in outcome.moved], ["zostanie.pdf"])
        self.assertEqual(sorted(reason for _, reason in outcome.skipped), ["file is gone", "file is gone"])
        self.assertEqual(progress, [(1, 3), (2, 3), (3, 3)])

    def test_apply_can_be_stopped(self) -> None:
        self.touch("faktura.pdf")
        stop = threading.Event()
        stop.set()
        outcome = apply_plan(make_plan(self.root, 30), stop=stop)
        self.assertTrue(outcome.cancelled)
        self.assertTrue((self.root / "faktura.pdf").exists())


if __name__ == "__main__":
    unittest.main()
