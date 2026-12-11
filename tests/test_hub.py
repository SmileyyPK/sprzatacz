"""SmileyyHub contract: --settings and --language are taken out of the arguments."""

import unittest

from sprzatacz.hub import parse


class HubArgsTest(unittest.TestCase):
    def test_nothing(self):
        args = parse([])
        self.assertFalse(args.settings)
        self.assertIsNone(args.language)
        self.assertEqual(args.rest, [])

    def test_settings_and_language(self):
        args = parse(["--language", "pl", "--settings"])
        self.assertTrue(args.settings)
        self.assertEqual(args.language, "pl")
        self.assertEqual(args.rest, [])

    def test_equals_form_and_case(self):
        self.assertEqual(parse(["--language=EN"]).language, "en")

    def test_unknown_language_is_ignored(self):
        args = parse(["--language", "de", "--settings"])
        self.assertIsNone(args.language)
        self.assertTrue(args.settings)

    def test_language_without_value(self):
        args = parse(["--language"])
        self.assertIsNone(args.language)
        self.assertEqual(args.rest, [])

    def test_other_arguments_stay(self):
        args = parse(["-psn_0_123", "--settings", "song.mp3"])
        self.assertEqual(args.rest, ["-psn_0_123", "song.mp3"])


class StartTest(unittest.TestCase):
    """Start z SmileyyHub: --language trafia do settings.json, --settings zawsze otwiera okno."""

    def setUp(self):
        import tempfile
        from pathlib import Path
        from unittest import mock

        from sprzatacz import i18n

        self.tmp = tempfile.TemporaryDirectory()
        self.folder = Path(self.tmp.name)
        patcher = mock.patch("sprzatacz.settings.config_dir", lambda: self.folder)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.addCleanup(i18n.set_language, "en")
        self.addCleanup(self.tmp.cleanup)

    def test_language_is_saved(self):
        from sprzatacz.gui import apply_hub_args
        from sprzatacz.settings import Settings

        hub = apply_hub_args(["--language", "pl", "--dry-run"])
        self.assertEqual(Settings.load().language, "pl")
        self.assertEqual(hub.rest, ["--dry-run"])
        self.assertFalse(hub.settings)

    def test_settings_opens_the_window_not_the_cleanup(self):
        from unittest import mock

        from sprzatacz import __main__ as entry

        with mock.patch("sprzatacz.gui.run") as run, mock.patch.object(entry, "make_plan", create=True) as plan:
            entry.main(["--settings"])
        run.assert_called_once_with(open_settings=True)
        plan.assert_not_called()

    def test_terminal_mode_still_works(self):
        from unittest import mock

        from sprzatacz import __main__ as entry

        downloads = self.folder / "Downloads"
        downloads.mkdir()
        (downloads / "photo.jpg").write_bytes(b"x")
        with mock.patch("sprzatacz.gui.run") as run:
            entry.main([str(downloads), "--dry-run", "--language", "pl"])
        run.assert_not_called()
        self.assertTrue((downloads / "photo.jpg").exists())


if __name__ == "__main__":
    unittest.main()
