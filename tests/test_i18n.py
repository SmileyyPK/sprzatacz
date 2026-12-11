import json
import string
import tempfile
import unittest
from pathlib import Path

from sprzatacz import i18n
from sprzatacz.i18n import STRINGS, category_label, get_language, set_language, t, tn
from sprzatacz.rules import RuleError, make_rule
from sprzatacz.settings import Settings


def fields(text: str) -> set:
    return {name for _, name, _, _ in string.Formatter().parse(text) if name is not None}


class LanguageTest(unittest.TestCase):
    def tearDown(self) -> None:
        set_language("en")

    def test_default_is_english(self) -> None:
        self.assertEqual(i18n.DEFAULT, "en")
        self.assertEqual(get_language(), "en")
        self.assertEqual(t("clean.button"), "Clean up")
        self.assertEqual(Settings().language, "en")

    def test_switch_to_polish(self) -> None:
        set_language("pl")
        self.assertEqual(get_language(), "pl")
        self.assertEqual(t("clean.button"), "Posprzątaj")
        self.assertEqual(tn("n.files", 22), "22 pliki")
        with self.assertRaisesRegex(RuleError, "wzorzec"):
            make_rule("", "x")
        set_language("en")
        self.assertEqual(t("clean.button"), "Clean up")
        with self.assertRaisesRegex(RuleError, "pattern"):
            make_rule("", "x")

    def test_unknown_language_falls_back_to_english(self) -> None:
        self.assertEqual(set_language("de"), "en")
        self.assertEqual(set_language(None), "en")

    def test_english_plurals(self) -> None:
        self.assertEqual(tn("n.files", 1), "1 file")
        self.assertEqual(tn("n.files", 0), "0 files")
        self.assertEqual(tn("n.days", 2), "2 days")

    def test_category_labels(self) -> None:
        self.assertEqual(category_label("Zdjecia"), "Photos · Zdjecia/")
        self.assertEqual(category_label("PDF"), "PDF/")
        self.assertEqual(category_label("Dokumenty/Faktury"), "Dokumenty/Faktury/")  # własna reguła
        set_language("pl")
        self.assertEqual(category_label("Zdjecia"), "Zdjecia/")


class TranslationTableTest(unittest.TestCase):
    def test_same_keys_in_both_languages(self) -> None:
        self.assertEqual(set(STRINGS["en"]) ^ set(STRINGS["pl"]), set())

    def test_placeholders_match(self) -> None:
        for key, english in STRINGS["en"].items():
            polish = STRINGS["pl"][key]
            with self.subTest(key=key):
                self.assertEqual(type(english), type(polish))
                en_forms = english if isinstance(english, tuple) else (english,)
                pl_forms = polish if isinstance(polish, tuple) else (polish,)
                expected = fields(en_forms[0])
                for form in (*en_forms, *pl_forms):
                    self.assertEqual(fields(form), expected, form)

    def test_plural_form_counts(self) -> None:
        for key, value in STRINGS["en"].items():
            if isinstance(value, tuple):
                with self.subTest(key=key):
                    self.assertEqual(len(value), 2)
                    self.assertEqual(len(STRINGS["pl"][key]), 3)

    def test_no_empty_texts(self) -> None:
        for language, table in STRINGS.items():
            for key, value in table.items():
                with self.subTest(language=language, key=key):
                    self.assertTrue(all(value) if isinstance(value, tuple) else value)


class LanguageSettingTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.path = Path(self._tmp.name) / "settings.json"

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_language_persists(self) -> None:
        settings = Settings()
        settings.language = "pl"
        settings.save(self.path)
        self.assertEqual(json.loads(self.path.read_text("utf-8"))["language"], "pl")
        self.assertEqual(Settings.load(self.path).language, "pl")

    def test_old_settings_without_language_get_english(self) -> None:
        self.path.write_text(json.dumps({"days": 14}), "utf-8")
        settings = Settings.load(self.path)
        self.assertEqual(settings.days, 14)
        self.assertEqual(settings.language, "en")

    def test_unknown_language_in_file_gets_english(self) -> None:
        self.path.write_text(json.dumps({"language": "xx"}), "utf-8")
        self.assertEqual(Settings.load(self.path).language, "en")


if __name__ == "__main__":
    unittest.main()
