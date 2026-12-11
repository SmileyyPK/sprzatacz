import os
import unittest
from pathlib import Path

from sprzatacz.gui.texts import badge, display_path, files, human_size, plural, shorten
from sprzatacz.i18n import set_language


class TextsTest(unittest.TestCase):
    def test_plural(self) -> None:
        forms = ("plik", "pliki", "plików")
        self.assertEqual([plural(n, *forms) for n in (0, 1, 2, 4, 5, 12, 14, 21, 22, 25, 102, 112)],
                         ["plików", "plik", "pliki", "pliki", "plików", "plików", "plików", "plików", "pliki",
                          "plików", "pliki", "plików"])
        self.assertEqual(files(1), "1 file")
        self.assertEqual(files(3), "3 files")
        set_language("pl")
        try:
            self.assertEqual(files(3), "3 pliki")
            self.assertEqual(files(5), "5 plików")
        finally:
            set_language("en")

    def test_human_size(self) -> None:
        self.assertEqual(human_size(512), "512 B")
        self.assertEqual(human_size(820 * 1024), "820 KB")
        self.assertEqual(human_size(int(12.4 * 1024 * 1024)), "12.4 MB")
        set_language("pl")
        try:
            self.assertEqual(human_size(int(12.4 * 1024 * 1024)), "12,4 MB")
            self.assertEqual(human_size(1024 * 1024), "1 MB")
        finally:
            set_language("en")
        self.assertEqual(human_size(1024 * 1024), "1 MB")
        self.assertEqual(human_size(3 * 1024 ** 3), "3 GB")

    def test_shorten_keeps_extension(self) -> None:
        self.assertEqual(shorten("krotki.pdf", 20), "krotki.pdf")
        long = "bardzo-dluga-nazwa-pliku-ktora-sie-nie-miesci.pdf"
        short = shorten(long, 24)
        self.assertEqual(len(short), 24)
        self.assertTrue(short.endswith(".pdf"))
        self.assertIn("…", short)

    def test_display_path(self) -> None:
        home = Path("/home/ja")
        self.assertEqual(display_path(home / "Downloads", home), f"~{os.sep}Downloads")
        self.assertEqual(display_path(home, home), "~")
        self.assertEqual(display_path(Path("/tmp/x"), home), str(Path("/tmp/x")))

    def test_badge(self) -> None:
        self.assertEqual(badge(Path("a.pdf")), "PDF")
        self.assertEqual(badge(Path("b.AppImage")), "APPI")
        self.assertEqual(badge(Path("bez_rozszerzenia")), "—")


if __name__ == "__main__":
    unittest.main()
