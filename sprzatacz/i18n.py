"""All user-visible texts in English (default) and Polish.

    t("key", name=...)      -> text in the current language
    tn("key", n, ...)       -> plural form for the number n ({n} is filled in)
    set_language("pl")      -> switch (the window saves the choice in settings.json)

English is the base language: it is used when no language is saved. The OS language
is not auto-detected. Folder names created on disk (Zdjecia, Instalatory, …) are not
translated: they are real paths, see categories.py.
"""

from __future__ import annotations

from typing import Union

LANGUAGES = ("en", "pl")
DEFAULT = "en"
LANGUAGE_NAMES = {"en": "English", "pl": "Polski"}

_current = DEFAULT

Entry = Union[str, tuple]

STRINGS: dict[str, dict[str, Entry]] = {
    "en": {
        # --- plural forms: (one, other) ---
        "n.files": ("{n} file", "{n} files"),
        "n.days": ("{n} day", "{n} days"),
        "n.folders_to": ("{n} folder", "{n} folders"),
        "n.folders_in": ("{n} folder", "{n} folders"),
        "n.installers": ("{n} old installer", "{n} old installers"),
        "n.duplicates": ("{n} duplicate", "{n} duplicates"),
        "n.is_waiting": ("{files} is in the Trash — restore it from there.",
                         "{files} are in the Trash — restore them from there."),
        "n.came_back": ("{files} is back in place.", "{files} are back in place."),
        "n.waits": ("{files} is waiting in the Trash — restore it from there if you need it.",
                    "{files} are waiting in the Trash — restore them from there if you need them."),

        # --- categories (labels only; folders on disk keep their names) ---
        "cat.Zdjecia": "Photos",
        "cat.Instalatory": "Installers",
        "cat.Archiwa": "Archives",
        "cat.Dokumenty": "Documents",
        "cat.Wideo": "Video",
        "cat.Muzyka": "Music",
        "cat.Nieznane": "Other",
        "cat.chip": "{label} · {folder}/",

        # --- rules ---
        "rule.need_pattern": "Enter a name pattern, e.g. invoice*.pdf or .stl",
        "rule.no_slashes": "The pattern is just a file name, without slashes",
        "rule.need_target": "Enter a target folder, e.g. Documents/Invoices",
        "rule.no_dotdot": "The target folder can't contain “..”",
        "rule.format": "Write the rule as: pattern → folder, e.g. invoice*.pdf → Documents/Invoices",

        # --- reasons a file was skipped ---
        "reason.gone": "file is gone",
        "reason.no_access": "no access",
        "reason.original_gone": "original is gone",
        "reason.changed": "file changed since the preview",
        "reason.downloading": "file is still downloading",
        "reason.moved_away": "file is gone or was moved",

        # --- log (terminal and the status line while watching) ---
        "log.moved_prefix": "Moved ",
        "log.trashed_prefix": "To Trash: ",
        "log.moved": "Moved {name} -> {target}/",
        "log.trashed_duplicate": "To Trash: duplicate {name}",
        "log.trashed_installer": "To Trash: old installer {name}",
        "log.dry_trash": "[dry-run] To Trash: {name}",
        "log.dry_trash_installer": "[dry-run] To Trash: old installer {name}",
        "log.watching": "Watching {where}",
        "log.watching_ctrl_c": "Watching {where} (Ctrl+C to stop)",
        "log.check_failed": "Couldn't check {name}: {error}",
        "log.installers_failed": "Couldn't move installers from {root} to the Trash: {error}",
        "log.stopping": "Stopping.",
        "log.watch_stopped": "Watching stopped: {error}",
        "log.history_failed": "Couldn't save the history — this cleanup can't be undone with the button.",

        # --- update check ---
        "upd.no_release": "There are no releases on GitHub yet.",
        "upd.rate_limit": "GitHub is limiting requests right now. Try again later.",
        "upd.http_error": "GitHub responded with error {code}.",
        "upd.offline": "Can't reach GitHub. Check your internet connection.",
        "upd.no_version": "GitHub returned a release without a version number.",
        "upd.failed": "Couldn't check for updates ({name}).",

        # --- command line ---
        "cli.description": "Tidies up folders (e.g. Downloads and Desktop): sorts files by type and your own "
                           "rules, moves old installers and duplicates to the Trash. Every cleanup can be "
                           "undone (--undo).",
        "cli.folders": "folders to clean (default ~/Downloads)",
        "cli.days": "after how many days installers go to the Trash (default 30)",
        "cli.keep": "don't remove old installers",
        "cli.duplicates": "move second copies of the same files to the Trash",
        "cli.photos": "photos into Zdjecia/Year/Month",
        "cli.rule_metavar": "PATTERN=FOLDER",
        "cli.rule": 'your own rule, e.g. --rule "invoice*.pdf=Documents/Invoices" (can repeat)',
        "cli.watch": "run in the background and clean up as files arrive",
        "cli.dry_run": "only show what would happen",
        "cli.undo": "undo the last cleanup",
        "cli.nothing_to_undo": "Nothing to undo.",
        "cli.undone": "Undone: {n} files are back in place.",
        "cli.skipped": "Skipped {name} — {reason}",
        "cli.in_trash": "{n} files are in the Trash — restore them from there if you need them.",
        "cli.no_folder": "Folder doesn't exist: {path}",
        "cli.preview": "Preview: {moves} to move, {removals} to the Trash.",
        "cli.done": "Done: moved {moved}, {removed} to the Trash. Undo: python -m sprzatacz --undo",

        # --- terminal mode of the downloaded app (Sprzatacz --terminal) ---
        "term.title": "  🧹 Sprzątacz – tidy up your Downloads folder",
        "term.folder_prompt": "\nFolder to clean [Enter = {default}]: ",
        "term.days_prompt": "After how many days should old installers go to the Trash? [Enter = 30]: ",
        "term.preview": "\nPreview – nothing is changed yet:\n",
        "term.to_trash": "   {name} -> Trash",
        "term.nothing": "\nNothing to do – the folder is already tidy ✨",
        "term.summary": "\nTo move: {moves}, to the Trash: {removals}",
        "term.ask_clean": "Clean up now? [y/N]: ",
        "term.done": "\nDone! ✅  Undo: the “Undo” button in the window or `Sprzatacz --undo`.",
        "term.cancelled": "Cancelled – nothing was changed.",
        "term.ask_watch": "\nKeep the folder tidy in the background while this window is open? [y/N]: ",
        "term.watching": "Running in the background. Close the window or press Ctrl+C to stop.",
        "term.press_enter": "\nPress Enter to close…",

        # --- window ---
        "app.tagline": "NOTHING DISAPPEARS WITHOUT YOUR CONSENT",
        "app.rules_title": "Sprzątacz · rules",
        "update.available": "New version {version} is ready",
        "update.later": "Later",
        "update.download": "Download",
        "update.checking": "checking…",
        "update.latest": "you have the latest version ({version})",

        "section.folders": "FOLDERS",
        "section.rules": "RULES",
        "section.preview": "PREVIEW",
        "section.result": "RESULT",

        "folders.add": "Add folder…",
        "folders.note": "I tidy up loose files — subfolders stay untouched.",
        "folders.dialog": "Add a folder to clean",

        "opt.installers": "Installers to Trash after",
        "opt.days": "days",
        "opt.duplicates": "Duplicates to Trash",
        "opt.photos": "Photos: Year/Month",
        "opt.rules": "Custom rules…",
        "opt.rules_count": "Custom rules · {n}",
        "opt.language": "Language",

        "preview.refresh": "Refresh",
        "preview.trash_chip": "trash",
        "preview.group_trash": "TO TRASH · {size}",
        "preview.group_move": "TO MOVE",
        "preview.more": "+ {files} more — all of them are in the summary",
        "preview.name_taken": "  · name taken",
        "preview.duplicate_of": "× to Trash · copy of {name}",
        "preview.from_folder": "from {folder}/",
        "preview.loose": "loose",
        "preview.installer": "× to Trash · unchanged for {age} · {where}",
        "preview.tidy": "Already tidy",
        "preview.nothing": "Nothing to move or trash in {where}.",

        "problem.no_folder": "No such folder",
        "problem.missing": "{path} doesn't exist. Remove it from the list or add another one with “Add folder…”.",
        "problem.no_access": "No access to the folder",
        "problem.hint_mac": "Allow it in System Settings → Privacy & Security → Files and Folders.",
        "problem.hint_other": "Check the folder's permissions or choose another one.",
        "problem.read_failed": "Couldn't read the folder",
        "problem.failed": "Something went wrong",

        "footer.shortcuts": "  ·  {mod}R refresh  ·  {mod}O add folder  ·  {mod}Z undo",
        "footer.note": "nothing is gone for good — everything goes to the Trash",

        "status.idle": "new files go straight into folders while the window is open",
        "status.starting": "starting…",
        "status.watching": "watching in the background",
        "status.watching_locked": "watching in the background — change settings after turning it off",
        "status.watching_event": "watching · {time}  {text}",
        "status.trash_arrow": "trash ← ",
        "status.nothing_to_undo": "nothing to undo",
        "status.watch_failed": "watching stopped: {error}",
        "status.watch_ended": "watching ended",

        "summary.move": "I'll move {files} to {folders}.",
        "summary.trash": "I'll move {what} · {size} to the Trash.",

        "confirm.overline": "BEFORE I CHANGE ANYTHING",
        "confirm.cancel": "Cancel",
        "clean.title": "Clean up now",
        "clean.button": "Clean up",
        "clean.busy": "Cleaning…",
        "clean.note_trash": "You can restore files from the Trash at any time, and undo the moves with the “Undo” button.",
        "clean.note_move": "Files only change folders — the “Undo” button puts them back.",

        "result.done": "Done",
        "result.moved": "Moved {files} to {folders}.",
        "result.trashed": "{files} went to the Trash ({size}) — you can restore them from there at any time.",
        "result.nothing": "Nothing was changed.",
        "result.cancelled": "Stopped midway. ",
        "result.skipped": "Skipped {files} (e.g. {name} — {reason}). They stayed where they were.",
        "result.open_folder": "Open folder",
        "result.open_folders": "Open folders",
        "result.new_preview": "New preview",
        "result.undo_this": "Undo this cleanup",

        "undo.button": "Undo",
        "undo.busy": "Undoing…",
        "undo.title": "Undo the last cleanup",
        "undo.move_back": "I'll move {files} back where they were.",
        "undo.remove_dirs": "I'll remove the empty folders that were created then.",
        "undo.note": "Cleanup from {when}. Files that have moved since then will be left alone.",
        "undo.date": "%b %d, %H:%M",
        "undo.done": "Undone",
        "undo.none_back": "No file went back in place.",
        "undo.renamed": "{n} under a new name, because the old one was taken.",
        "undo.skipped": "Skipped {files} (e.g. {name} — {reason}).",

        "rules.overline": "BEFORE THE USUAL CATEGORIES",
        "rules.heading": "Custom rules",
        "rules.intro": "A file matching the pattern goes to the chosen folder. The first matching rule wins.",
        "rules.pattern_hint": "invoice*.pdf",
        "rules.target_hint": "Documents/Invoices",
        "rules.add": "Add",
        "rules.help": "Pattern: * means any characters, “.stl” alone is an extension, and a plain word is "
                      "part of the name. The folder is relative to the cleaned folder; a full path (e.g. "
                      "~/Documents/Invoices) works too.",
        "rules.save": "Save",
        "rules.empty": "No rules yet — add the first one below.",
        "rules.exists": "This rule already exists.",

        "watch.switch": "Watch in background",
        "watch.title": "Watch in background",
        "watch.button": "Start watching",
        "watch.line": "Then every new file goes straight into its folder.",
        "watch.note": "First the cleanup from the preview (it can be undone), then watching — while this "
                      "window is open.",
        "watch.note_installers": " I check old installers every hour and move them to the Trash.",
    },
    "pl": {
        # --- formy liczebników: (1, 2–4, 5+) ---
        "n.files": ("{n} plik", "{n} pliki", "{n} plików"),
        "n.days": ("{n} dzień", "{n} dni", "{n} dni"),
        "n.folders_to": ("{n} folderu", "{n} folderów", "{n} folderów"),
        "n.folders_in": ("{n} folderze", "{n} folderach", "{n} folderach"),
        "n.installers": ("{n} stary instalator", "{n} stare instalatory", "{n} starych instalatorów"),
        "n.duplicates": ("{n} duplikat", "{n} duplikaty", "{n} duplikatów"),
        "n.is_waiting": ("{files} jest w koszu — przywrócisz je stamtąd.",
                         "{files} są w koszu — przywrócisz je stamtąd.",
                         "{files} jest w koszu — przywrócisz je stamtąd."),
        "n.came_back": ("{files} wrócił na miejsce.", "{files} wróciły na miejsce.", "{files} wróciło na miejsce."),
        "n.waits": ("{files} czeka w koszu — przywróć je stamtąd, jeśli są potrzebne.",
                    "{files} czekają w koszu — przywróć je stamtąd, jeśli są potrzebne.",
                    "{files} czeka w koszu — przywróć je stamtąd, jeśli są potrzebne."),

        "cat.Zdjecia": "Zdjecia",
        "cat.Instalatory": "Instalatory",
        "cat.Archiwa": "Archiwa",
        "cat.Dokumenty": "Dokumenty",
        "cat.Wideo": "Wideo",
        "cat.Muzyka": "Muzyka",
        "cat.Nieznane": "Nieznane",
        "cat.chip": "{label} · {folder}/",

        "rule.need_pattern": "Podaj wzorzec nazwy, np. faktura*.pdf albo .stl",
        "rule.no_slashes": "Wzorzec to sama nazwa pliku, bez ukośników",
        "rule.need_target": "Podaj folder docelowy, np. Dokumenty/Faktury",
        "rule.no_dotdot": "Folder docelowy nie może zawierać „..”",
        "rule.format": "Zapisz regułę jako: wzorzec → folder, np. faktura*.pdf → Dokumenty/Faktury",

        "reason.gone": "plik zniknął",
        "reason.no_access": "brak dostępu",
        "reason.original_gone": "oryginał zniknął",
        "reason.changed": "plik zmienił się od podglądu",
        "reason.downloading": "plik jest jeszcze pobierany",
        "reason.moved_away": "plik zniknął albo zmienił miejsce",

        "log.moved_prefix": "Przeniesiono ",
        "log.trashed_prefix": "Do kosza: ",
        "log.moved": "Przeniesiono {name} -> {target}/",
        "log.trashed_duplicate": "Do kosza: duplikat {name}",
        "log.trashed_installer": "Do kosza: stary instalator {name}",
        "log.dry_trash": "[dry-run] Do kosza: {name}",
        "log.dry_trash_installer": "[dry-run] Do kosza: stary instalator {name}",
        "log.watching": "Obserwuję {where}",
        "log.watching_ctrl_c": "Obserwuję {where} (Ctrl+C aby zakończyć)",
        "log.check_failed": "Nie udało się sprawdzić {name}: {error}",
        "log.installers_failed": "Nie udało się wyrzucić instalatorów z {root}: {error}",
        "log.stopping": "Kończę pracę.",
        "log.watch_stopped": "Pilnowanie przerwane: {error}",
        "log.history_failed": "Nie udało się zapisać dziennika — tego sprzątania nie cofniesz przyciskiem.",

        "upd.no_release": "Na GitHubie nie ma jeszcze żadnego wydania.",
        "upd.rate_limit": "GitHub chwilowo ograniczył liczbę zapytań. Spróbuj później.",
        "upd.http_error": "GitHub odpowiedział błędem {code}.",
        "upd.offline": "Brak połączenia z GitHubem. Sprawdź internet.",
        "upd.no_version": "GitHub zwrócił wydanie bez numeru wersji.",
        "upd.failed": "Nie udało się sprawdzić aktualizacji ({name}).",

        "cli.description": "Porządkuje foldery (np. Pobrane i Pulpit): sortuje pliki według typu i własnych "
                           "reguł, stare instalatory i duplikaty wyrzuca do kosza. Każde sprzątanie da się "
                           "cofnąć (--undo).",
        "cli.folders": "foldery do sprzątania (domyślnie ~/Downloads)",
        "cli.days": "po ilu dniach wyrzucać instalatory (domyślnie 30)",
        "cli.keep": "nie wyrzucaj starych instalatorów",
        "cli.duplicates": "drugie kopie tych samych plików wyrzuć do kosza",
        "cli.photos": "zdjęcia do Zdjecia/Rok/Miesiąc",
        "cli.rule_metavar": "WZORZEC=FOLDER",
        "cli.rule": 'własna reguła, np. --rule "faktura*.pdf=Dokumenty/Faktury" (można kilka)',
        "cli.watch": "działaj w tle i sprzątaj na bieżąco",
        "cli.dry_run": "tylko pokaż, co by się stało",
        "cli.undo": "cofnij ostatnie sprzątanie",
        "cli.nothing_to_undo": "Nie ma czego cofać.",
        "cli.undone": "Cofnięto: {n} plików wróciło na miejsce.",
        "cli.skipped": "Pominięto {name} — {reason}",
        "cli.in_trash": "{n} plików jest w koszu — przywróć je z kosza, jeśli ich potrzebujesz.",
        "cli.no_folder": "Folder nie istnieje: {path}",
        "cli.preview": "Podgląd: do przeniesienia {moves}, do kosza {removals}.",
        "cli.done": "Gotowe: przeniesiono {moved}, do kosza {removed}. Cofnięcie: python -m sprzatacz --undo",

        "term.title": "  🧹 Sprzątacz – porządek w folderze Pobrane",
        "term.folder_prompt": "\nFolder do sprzątania [Enter = {default}]: ",
        "term.days_prompt": "Po ilu dniach wyrzucać stare instalatory do kosza? [Enter = 30]: ",
        "term.preview": "\nPodgląd – na razie niczego nie zmieniam:\n",
        "term.to_trash": "   {name} -> kosz",
        "term.nothing": "\nNic do zrobienia – folder jest już w porządku ✨",
        "term.summary": "\nDo przeniesienia: {moves}, do kosza: {removals}",
        "term.ask_clean": "Posprzątać teraz? [t/N]: ",
        "term.done": "\nGotowe! ✅  Cofnięcie: przycisk „Cofnij” w oknie albo `Sprzatacz --undo`.",
        "term.cancelled": "Anulowano – nic nie zostało zmienione.",
        "term.ask_watch": "\nPilnować porządku w tle, dopóki to okno jest otwarte? [t/N]: ",
        "term.watching": "Działam w tle. Zamknij okno albo wciśnij Ctrl+C, żeby zakończyć.",
        "term.press_enter": "\nWciśnij Enter, żeby zamknąć…",

        "app.tagline": "NIC NIE ZNIKA BEZ TWOJEJ ZGODY",
        "app.rules_title": "Sprzątacz · reguły",
        "update.available": "Nowa wersja {version} jest gotowa",
        "update.later": "Później",
        "update.download": "Pobierz",
        "update.checking": "sprawdzam…",
        "update.latest": "masz najnowszą wersję ({version})",

        "section.folders": "FOLDERY",
        "section.rules": "ZASADY",
        "section.preview": "PODGLĄD",
        "section.result": "WYNIK",

        "folders.add": "Dodaj folder…",
        "folders.note": "Porządkuję pliki leżące luzem — podfoldery zostają nietknięte.",
        "folders.dialog": "Dodaj folder do sprzątania",

        "opt.installers": "Instalatory do kosza po",
        "opt.days": "dniach",
        "opt.duplicates": "Duplikaty do kosza",
        "opt.photos": "Zdjęcia: Rok/Miesiąc",
        "opt.rules": "Własne reguły…",
        "opt.rules_count": "Własne reguły · {n}",
        "opt.language": "Język",

        "preview.refresh": "Odśwież",
        "preview.trash_chip": "kosz",
        "preview.group_trash": "DO KOSZA · {size}",
        "preview.group_move": "DO PRZENIESIENIA",
        "preview.more": "+ {files} więcej — wszystkie są w podsumowaniu",
        "preview.name_taken": "  · nazwa zajęta",
        "preview.duplicate_of": "× do kosza · kopia pliku {name}",
        "preview.from_folder": "z {folder}/",
        "preview.loose": "leży luzem",
        "preview.installer": "× do kosza · {age} bez zmian · {where}",
        "preview.tidy": "Tu już jest porządek",
        "preview.nothing": "Nic do przeniesienia ani do kosza w {where}.",

        "problem.no_folder": "Nie ma takiego folderu",
        "problem.missing": "{path} nie istnieje. Usuń go z listy albo dodaj inny przyciskiem „Dodaj folder…”.",
        "problem.no_access": "Brak dostępu do folderu",
        "problem.hint_mac": "Zezwól w Ustawieniach systemowych → Prywatność i ochrona → Pliki i foldery.",
        "problem.hint_other": "Sprawdź uprawnienia folderu albo wybierz inny.",
        "problem.read_failed": "Nie udało się odczytać folderu",
        "problem.failed": "Coś poszło nie tak",

        "footer.shortcuts": "  ·  {mod}R odśwież  ·  {mod}O dodaj folder  ·  {mod}Z cofnij",
        "footer.note": "nic nie znika na zawsze — wszystko trafia do kosza",

        "status.idle": "nowe pliki od razu trafią do folderów, dopóki okno jest otwarte",
        "status.starting": "zaczynam…",
        "status.watching": "pilnuję w tle",
        "status.watching_locked": "pilnuję w tle — ustawienia zmienisz po wyłączeniu",
        "status.watching_event": "pilnuję · {time}  {text}",
        "status.trash_arrow": "kosz ← ",
        "status.nothing_to_undo": "nie ma czego cofać",
        "status.watch_failed": "pilnowanie przerwane: {error}",
        "status.watch_ended": "pilnowanie zakończone",

        "summary.move": "Przeniosę {files} do {folders}.",
        "summary.trash": "Wyrzucę do kosza {what} · {size}.",

        "confirm.overline": "ZANIM COKOLWIEK ZMIENIĘ",
        "confirm.cancel": "Anuluj",
        "clean.title": "Posprzątać teraz",
        "clean.button": "Posprzątaj",
        "clean.busy": "Sprzątam…",
        "clean.note_trash": "Pliki z kosza odzyskasz w każdej chwili, a przeniesienia cofniesz przyciskiem „Cofnij”.",
        "clean.note_move": "Pliki tylko zmienią folder — przyciskiem „Cofnij” wrócą na miejsce.",

        "result.done": "Gotowe",
        "result.moved": "Przeniesiono {files} do {folders}.",
        "result.trashed": "Do kosza trafiło {files} ({size}) — odzyskasz je stamtąd w każdej chwili.",
        "result.nothing": "Nic nie zostało zmienione.",
        "result.cancelled": "Przerwano w trakcie. ",
        "result.skipped": "Pominięto {files} (np. {name} — {reason}). Zostały na miejscu.",
        "result.open_folder": "Otwórz folder",
        "result.open_folders": "Otwórz foldery",
        "result.new_preview": "Nowy podgląd",
        "result.undo_this": "Cofnij to sprzątanie",

        "undo.button": "Cofnij",
        "undo.busy": "Cofam…",
        "undo.title": "Cofnąć ostatnie sprzątanie",
        "undo.move_back": "Przeniosę {files} z powrotem na miejsce.",
        "undo.remove_dirs": "Usunę puste foldery, które wtedy powstały.",
        "undo.note": "Sprzątanie z {when}. Pliki, które od tamtej pory zmieniły miejsce, zostawię w spokoju.",
        "undo.date": "%d.%m, %H:%M",
        "undo.done": "Cofnięto",
        "undo.none_back": "Żaden plik nie wrócił na miejsce.",
        "undo.renamed": "{n} pod nową nazwą, bo stara była zajęta.",
        "undo.skipped": "Pominięto {files} (np. {name} — {reason}).",

        "rules.overline": "PRZED ZWYKŁYMI KATEGORIAMI",
        "rules.heading": "Własne reguły",
        "rules.intro": "Plik pasujący do wzorca trafi do wybranego folderu. Wygrywa pierwsza pasująca reguła.",
        "rules.pattern_hint": "faktura*.pdf",
        "rules.target_hint": "Dokumenty/Faktury",
        "rules.add": "Dodaj",
        "rules.help": "Wzorzec: * to dowolny ciąg znaków, samo „.stl” to rozszerzenie, a samo słowo to "
                      "fragment nazwy. Folder liczę od sprzątanego folderu; pełna ścieżka (np. "
                      "~/Documents/Faktury) też działa.",
        "rules.save": "Zapisz",
        "rules.empty": "Brak reguł — dodaj pierwszą poniżej.",
        "rules.exists": "Taka reguła już jest.",

        "watch.switch": "Pilnuj w tle",
        "watch.title": "Pilnować w tle",
        "watch.button": "Włącz pilnowanie",
        "watch.line": "Potem każdy nowy plik od razu trafi do swojego folderu.",
        "watch.note": "Najpierw porządek z podglądu (da się go cofnąć), potem pilnowanie — dopóki to okno jest "
                      "otwarte.",
        "watch.note_installers": " Stare instalatory sprawdzam co godzinę i wyrzucam do kosza.",
    },
}


def normalize(language: object) -> str:
    """Known language code or the default (English)."""
    return language if isinstance(language, str) and language in LANGUAGES else DEFAULT


def set_language(language: object) -> str:
    global _current
    _current = normalize(language)
    return _current


def get_language() -> str:
    return _current


def _entry(key: str) -> Entry:
    table = STRINGS[_current]
    if key in table:
        return table[key]
    return STRINGS[DEFAULT].get(key, key)


def t(key: str, **kwargs) -> str:
    text = _entry(key)
    if isinstance(text, tuple):
        text = text[-1]
    return text.format(**kwargs) if kwargs else text


def plural_index(n: int, language: str) -> int:
    """English: 0 = one, 1 = other. Polish: 0 = 1 plik, 1 = 2 pliki, 2 = 5 plików (also 12–14, 22 = pliki)."""
    if language == "pl":
        if n == 1:
            return 0
        if 2 <= n % 10 <= 4 and not 12 <= n % 100 <= 14:
            return 1
        return 2
    return 0 if n == 1 else 1


def tn(key: str, n: int, **kwargs) -> str:
    """Plural form of `key` for the number n; `{n}` and other fields are filled in."""
    forms = _entry(key)
    if isinstance(forms, str):
        forms = (forms,)
    language = _current if key in STRINGS[_current] else DEFAULT
    text = forms[min(plural_index(n, language), len(forms) - 1)]
    return text.format(n=n, **kwargs)


def category_label(folder: str) -> str:
    """Chip text for a category: real folder name, plus a translation when it differs (Photos · Zdjecia/)."""
    key = f"cat.{folder}"
    if key not in STRINGS[DEFAULT]:
        return f"{folder}/"
    label = t(key)
    return f"{folder}/" if label == folder else t("cat.chip", label=label, folder=folder)
