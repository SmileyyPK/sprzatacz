"""Kosz, cofanie, własne reguły, duplikaty, zdjęcia według daty i kilka folderów naraz."""

import datetime as dt
import json
import os
import struct
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from sprzatacz.__main__ import main as cli_main
from sprzatacz.cleaner import Options, sort_folder
from sprzatacz.history import History, Record, undo
from sprzatacz.photos import date_folder, exif_date
from sprzatacz.plan import DUPLICATE, INSTALLER, apply_plan, make_plan
from sprzatacz.rules import Rule, RuleError, make_rule, parse_rule
from sprzatacz.settings import Settings
from tests.helpers import FakeTrash


def jpeg_with_exif(date: str, little_endian: bool = True) -> bytes:
    """Najmniejszy JPEG z segmentem EXIF i polem DateTimeOriginal."""
    order = "<" if little_endian else ">"
    value = date.encode("ascii") + b"\0"  # 20 bajtów
    # TIFF: nagłówek (8) + IFD0 z 1 wpisem (2+12+4=18) + Exif IFD z 1 wpisem (18) + data
    ifd0 = 8
    exif_ifd = ifd0 + 18
    data_offset = exif_ifd + 18
    tiff = (b"II" if little_endian else b"MM") + struct.pack(order + "HI", 42, ifd0)
    tiff += struct.pack(order + "H", 1) + struct.pack(order + "HHII", 0x8769, 4, 1, exif_ifd) + b"\0\0\0\0"
    tiff += struct.pack(order + "H", 1) + struct.pack(order + "HHII", 0x9003, 2, len(value), data_offset)
    tiff += b"\0\0\0\0" + value
    app1 = b"Exif\0\0" + tiff
    return b"\xff\xd8" + b"\xff\xe1" + struct.pack(">H", len(app1) + 2) + app1 + b"\xff\xd9"


class Base(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.base = Path(self._tmp.name).resolve()
        self.root = self.base / "Pobrane"
        self.root.mkdir()
        self.trash = FakeTrash(self.base / "Kosz").start()

    def tearDown(self) -> None:
        self.trash.stop()
        self._tmp.cleanup()

    def touch(self, relative: str, text: str = "x", age_days: float = 0, root: Path = None) -> Path:
        path = (root or self.root) / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        if age_days:
            past = time.time() - age_days * 86400
            os.utime(path, (past, past))
        return path

    def tree(self, root: Path = None) -> set:
        root = root or self.root
        return {p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()}


class RulesTest(unittest.TestCase):
    def test_patterns(self) -> None:
        self.assertTrue(Rule("faktura*.pdf", "Dokumenty/Faktury").matches("Faktura_2026-12.PDF"))
        self.assertFalse(Rule("faktura*.pdf", "x").matches("faktura.docx"))
        self.assertTrue(Rule(".stl", "Druk 3D").matches("benchy.STL"))
        self.assertFalse(Rule(".stl", "Druk 3D").matches("stl.txt"))
        self.assertTrue(Rule("paragon", "x").matches("mój paragon z biedronki.jpg"))
        self.assertTrue(Rule("*.tar.gz", "x").matches("paczka.tar.gz"))

    def test_parse_and_validate(self) -> None:
        self.assertEqual(parse_rule("faktura*.pdf → Dokumenty/Faktury"), Rule("faktura*.pdf", "Dokumenty/Faktury"))
        self.assertEqual(parse_rule(".stl -> Druk 3D/"), Rule(".stl", "Druk 3D"))
        self.assertEqual(parse_rule(".stl=Druk 3D"), Rule(".stl", "Druk 3D"))
        for bad in ("faktura.pdf", "* → x", ".stl → ", "a/b → x", ".stl → ../poza"):
            with self.assertRaises(RuleError):
                parse_rule(bad)

    def test_absolute_target(self) -> None:
        rule = make_rule(".stl", "~/Druk3D")
        self.assertEqual(rule.folder(Path("/x")), Path.home() / "Druk3D")
        self.assertEqual(make_rule(".stl", "Druk 3D").folder(Path("/x")), Path("/x/Druk 3D"))


class RulesInPlanTest(Base):
    def test_rules_win_over_categories(self) -> None:
        self.touch("faktura_12.pdf")
        self.touch("umowa.pdf")
        self.touch("benchy.stl")
        options = Options(rules=(Rule("faktura*.pdf", "Dokumenty/Faktury"), Rule(".stl", "Druk 3D")))
        plan = make_plan(self.root, options)
        self.assertEqual({m.source.name: m.category for m in plan.moves},
                         {"faktura_12.pdf": "Dokumenty/Faktury", "umowa.pdf": "PDF", "benchy.stl": "Druk 3D"})
        # Reguły najpierw, potem zwykłe kategorie.
        self.assertEqual(list(plan.counts()), ["Druk 3D", "Dokumenty/Faktury", "PDF"])
        apply_plan(plan)
        self.assertEqual(self.tree(), {"Dokumenty/Faktury/faktura_12.pdf", "PDF/umowa.pdf", "Druk 3D/benchy.stl"})

    def test_sort_folder_uses_rules(self) -> None:
        self.touch("benchy.stl")
        sort_folder(self.root, options=Options(rules=(Rule(".stl", "Druk 3D"),)))
        self.assertEqual(self.tree(), {"Druk 3D/benchy.stl"})


class PhotosTest(Base):
    def test_exif_date(self) -> None:
        for little in (True, False):
            self.assertEqual(exif_date(jpeg_with_exif("2019:07:14 10:20:30", little)),
                             dt.datetime(2019, 7, 14, 10, 20, 30))
        self.assertIsNone(exif_date(b"\xff\xd8\xff\xd9"))
        self.assertIsNone(exif_date(b"nie jpeg"))

    def test_photos_by_date(self) -> None:
        (self.root / "wakacje.jpg").write_bytes(jpeg_with_exif("2019:07:14 10:20:30"))
        png = self.touch("zrzut.png")
        when = dt.datetime(2024, 3, 5, 12).timestamp()
        os.utime(png, (when, when))
        self.touch("faktura.pdf")
        self.assertEqual(date_folder(png), "2024/03")

        plan = make_plan(self.root, Options(photos_by_date=True))
        self.assertEqual(plan.counts(), {"PDF": 1, "Zdjecia": 2})
        outcome = apply_plan(plan)
        self.assertEqual(self.tree(), {"Zdjecia/2019/07/wakacje.jpg", "Zdjecia/2024/03/zrzut.png", "PDF/faktura.pdf"})
        created = {p.relative_to(self.root).as_posix() for p in outcome.created_dirs}
        self.assertEqual(created, {"Zdjecia", "Zdjecia/2019", "Zdjecia/2019/07", "Zdjecia/2024", "Zdjecia/2024/03",
                                   "PDF"})

    def test_off_by_default(self) -> None:
        self.touch("kot.png")
        apply_plan(make_plan(self.root))
        self.assertEqual(self.tree(), {"Zdjecia/kot.png"})


class DuplicatesTest(Base):
    def test_second_download_goes_to_trash(self) -> None:
        self.touch("plan.pdf", "treść planu", age_days=2)
        self.touch("plan (1).pdf", "treść planu", age_days=1)
        self.touch("inny.pdf", "inna treść!")  # ten sam rozmiar, inna treść
        self.touch("pusty.txt", "")
        self.touch("pusty (1).txt", "")  # puste pliki to nie duplikaty
        plan = make_plan(self.root, Options(duplicates=True))
        self.assertEqual([(r.path.name, r.reason, r.original.name) for r in plan.duplicates],
                         [("plan (1).pdf", DUPLICATE, "plan.pdf")])
        self.assertEqual(sorted(m.source.name for m in plan.moves),
                         ["inny.pdf", "plan.pdf", "pusty (1).txt", "pusty.txt"])
        outcome = apply_plan(plan)
        self.assertEqual(self.trash.names, ["plan (1).pdf"])
        self.assertEqual(len(outcome.removed), 1)
        self.assertTrue((self.root / "PDF" / "plan.pdf").exists())

    def test_copy_of_already_sorted_file(self) -> None:
        self.touch("PDF/plan.pdf", "treść planu")
        self.touch("plan.pdf", "treść planu")
        plan = make_plan(self.root, Options(duplicates=True))
        self.assertEqual(plan.moves, [])
        self.assertEqual(plan.duplicates[0].original, self.root / "PDF" / "plan.pdf")

    def test_off_keeps_both(self) -> None:
        self.touch("plan.pdf", "treść")
        self.touch("plan (1).pdf", "treść")
        plan = make_plan(self.root, Options(duplicates=False))
        self.assertEqual(len(plan.moves), 2)
        self.assertEqual(plan.removals, [])

    def test_changed_after_preview_is_kept(self) -> None:
        self.touch("plan.pdf", "treść", age_days=1)
        copy = self.touch("plan (1).pdf", "treść")
        plan = make_plan(self.root, Options(duplicates=True))
        copy.write_text("TREŚĆ", encoding="utf-8")  # ten sam rozmiar, inna treść
        outcome = apply_plan(plan)
        self.assertEqual(self.trash.items, [])
        self.assertEqual(outcome.skipped, [(copy, "file changed since the preview")])
        self.assertTrue(copy.exists())


class MultipleFoldersTest(Base):
    def test_two_folders_in_one_plan(self) -> None:
        desktop = self.base / "Pulpit"
        desktop.mkdir()
        self.touch("faktura.pdf")
        self.touch("zrzut.png", root=desktop)
        self.touch("Instalatory/stary.dmg", age_days=90, root=desktop)
        plan = make_plan([self.root, desktop, self.root], Options())
        self.assertEqual(plan.roots, [self.root, desktop])  # bez powtórzeń
        self.assertEqual({(m.source.name, m.root) for m in plan.moves},
                         {("faktura.pdf", self.root), ("zrzut.png", desktop)})
        self.assertEqual([(r.path.name, r.reason) for r in plan.removals], [("stary.dmg", INSTALLER)])
        apply_plan(plan)
        self.assertEqual(self.tree(), {"PDF/faktura.pdf"})
        self.assertEqual(self.tree(desktop), {"Zdjecia/zrzut.png"})


class UndoTest(Base):
    def setUp(self) -> None:
        super().setUp()
        self.history = History(self.base / "config" / "history.json")

    def test_undo_restores_everything(self) -> None:
        for name in ("faktura.pdf", "kot.png", "benchy.stl", "dziwny.xyz"):
            self.touch(name)
        self.touch("PDF/stary.pdf")  # był wcześniej — zostaje
        before = self.tree()
        options = Options(rules=(Rule(".stl", "Hobby/Druk 3D"),), photos_by_date=True)
        outcome = apply_plan(make_plan(self.root, options))
        self.history.add(Record.from_outcome(outcome))
        self.assertNotEqual(self.tree(), before)

        record = self.history.pop()
        self.assertIsNone(self.history.last())
        result = undo(record)
        self.assertEqual(self.tree(), before)
        self.assertEqual(len(result.restored), 4)
        # Utworzone foldery znikają, istniejący PDF/ zostaje.
        self.assertEqual(sorted(p.name for p in self.root.iterdir()), sorted([*{"PDF"}, *before - {"PDF/stary.pdf"}]))

    def test_undo_when_name_is_taken_and_file_gone(self) -> None:
        self.touch("faktura.pdf", "stara")
        self.touch("umowa.pdf")
        outcome = apply_plan(make_plan(self.root))
        record = Record.from_outcome(outcome)
        self.touch("faktura.pdf", "nowa")  # ktoś pobrał plik o tej samej nazwie
        (self.root / "PDF" / "umowa.pdf").unlink()  # a ten usunął
        result = undo(record)
        self.assertEqual(result.renamed, 1)
        self.assertEqual((self.root / "faktura (1).pdf").read_text(), "stara")
        self.assertEqual((self.root / "faktura.pdf").read_text(), "nowa")
        self.assertEqual(len(result.skipped), 1)
        self.assertFalse((self.root / "PDF").exists())

    def test_folder_with_new_files_is_kept(self) -> None:
        self.touch("faktura.pdf")
        record = Record.from_outcome(apply_plan(make_plan(self.root)))
        self.touch("PDF/nowy.pdf")
        self.touch("PDF/.DS_Store")
        undo(record)
        self.assertTrue((self.root / "PDF" / "nowy.pdf").exists())

    def test_trashed_files_are_counted(self) -> None:
        self.touch("Instalatory/stary.dmg", age_days=90)
        record = Record.from_outcome(apply_plan(make_plan(self.root)))
        self.assertEqual(undo(record).trashed, 1)

    def test_history_file(self) -> None:
        self.assertTrue(self.history.add(Record(1.0)))  # puste sprzątanie nie trafia do dziennika
        self.assertEqual(self.history.records(), [])
        for i in range(25):
            self.history.add(Record(float(i), moves=[["a", "b"]]))
        records = self.history.records()
        self.assertEqual(len(records), 20)
        self.assertEqual(records[-1].when, 24.0)
        self.history.path.write_text("zepsuty json", encoding="utf-8")
        self.assertIsNone(self.history.last())


class SettingsTest(Base):
    def test_round_trip_and_bad_values(self) -> None:
        path = self.base / "settings.json"
        settings = Settings(folders=[str(self.root), "~/Desktop"], days=14, duplicates=False, photos_by_date=True)
        settings.set_rules([Rule(".stl", "Druk 3D")])
        settings.save(path)
        loaded = Settings.load(path)
        self.assertEqual(loaded, settings)
        options = loaded.options()
        self.assertEqual((options.max_age_days, options.duplicates, options.photos_by_date), (14, False, True))
        self.assertEqual(options.rules, (Rule(".stl", "Druk 3D"),))
        self.assertEqual(loaded.folder_paths()[1], Path.home() / "Desktop")

        path.write_text(json.dumps({"folders": [], "days": 5, "rules": [["", "x"], [".stl"], [".obj", "3D"]],
                                    "duplicates": "tak"}))
        loaded = Settings.load(path)
        self.assertEqual(len(loaded.folders), 1)
        self.assertEqual(loaded.days, 30)
        self.assertEqual(loaded.rules, [[".obj", "3D"]])
        self.assertTrue(loaded.duplicates)
        self.assertIsNone(Settings(delete_installers=False).options().max_age_days)


class CliTest(Base):
    def test_clean_and_undo(self) -> None:
        desktop = self.base / "Pulpit"
        desktop.mkdir()
        self.touch("faktura_1.pdf", "a")
        self.touch("faktura_1 (1).pdf", "a")
        self.touch("model.stl", root=desktop)
        history = History(self.base / "config" / "history.json")
        with mock.patch("sprzatacz.history.History", return_value=history):
            cli_main([str(self.root), str(desktop), "--duplicates", "--rule", "faktura*.pdf=Faktury",
                      "--rule", ".stl → Druk 3D"])
            self.assertEqual(self.tree(), {"Faktury/faktura_1.pdf"})
            self.assertEqual(self.tree(desktop), {"Druk 3D/model.stl"})
            self.assertEqual(len(self.trash.items), 1)
            cli_main(["--undo"])
        # Oryginał wrócił, folder Faktury zniknął, duplikat czeka w koszu.
        self.assertEqual(sorted(p.name for p in self.root.iterdir()), ["faktura_1.pdf"])
        self.assertEqual(self.tree(desktop), {"model.stl"})

    def test_dry_run_changes_nothing(self) -> None:
        self.touch("faktura.pdf")
        before = self.tree()
        with mock.patch("sprzatacz.history.History") as history:
            cli_main([str(self.root), "--dry-run", "--photos-by-date"])
        history.return_value.add.assert_not_called()
        self.assertEqual(self.tree(), before)


if __name__ == "__main__":
    unittest.main()
