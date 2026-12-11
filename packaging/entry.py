"""Punkt startowy wersji do pobrania (PyInstaller).

Bez argumentów (dwuklik) otwiera okno aplikacji: podgląd zmian, zgoda i dopiero wtedy sprzątanie.
Z argumentami działa jak `python -m sprzatacz ...` (np. `Sprzatacz --dry-run`).
`Sprzatacz --terminal` uruchamia dawny tryb w terminalu: podgląd i pytanie o zgodę,
żeby nic nie zostało przeniesione ani usunięte przez przypadek.
"""
import logging
import os
import sys
import traceback
from pathlib import Path

YES = ("t", "tak", "y", "yes")  # odpowiedzi „tak” po polsku i po angielsku


def ensure_console(new: bool = False) -> None:
    """Okienkowy .exe na Windowsie nie ma konsoli — podłącza ją dla trybów tekstowych.

    Najpierw próbuje okna, z którego uruchomiono program (cmd/PowerShell), a gdy go nie ma
    (albo `new=True`, bo tryb pyta o odpowiedzi) — otwiera nowe okno konsoli.
    """
    if sys.platform != "win32" or sys.stdout is not None:
        return
    import ctypes

    kernel32 = ctypes.windll.kernel32  # type: ignore[attr-defined]
    if new or not kernel32.AttachConsole(-1):  # -1 = ATTACH_PARENT_PROCESS
        kernel32.AllocConsole()
    sys.stdout = open("CONOUT$", "w", encoding="utf-8", buffering=1)
    sys.stderr = open("CONOUT$", "w", encoding="utf-8", buffering=1)
    sys.stdin = open("CONIN$", "r", encoding="utf-8")


def ask(prompt: str) -> str:
    try:
        return input(prompt).strip()
    except EOFError:
        return ""


def interactive() -> None:
    from dataclasses import replace

    from sprzatacz.history import History, Record
    from sprzatacz.i18n import set_language, t
    from sprzatacz.plan import apply_plan, make_plan
    from sprzatacz.settings import Settings

    logging.basicConfig(level=logging.INFO, format="   %(message)s", stream=sys.stdout)
    settings = Settings.load()  # reguły, duplikaty, zdjęcia według daty i język jak w oknie aplikacji
    set_language(settings.language)
    print("=" * 56)
    print(t("term.title"))
    print("=" * 56)
    default = Path.home() / "Downloads"
    answer = ask(t("term.folder_prompt", default=default)).strip('"').strip("'")
    root = Path(answer).expanduser() if answer else default
    if not root.is_dir():
        print(t("cli.no_folder", path=root))
        return
    days_text = ask(t("term.days_prompt"))
    days = int(days_text) if days_text.isdigit() else 30
    options = replace(settings.options(), max_age_days=days)

    print(t("term.preview"))
    plan = make_plan(root, options)
    for move in plan.moves:
        print(f"   {move.source.name} -> {move.category}/")
    for removal in plan.removals:
        print(t("term.to_trash", name=removal.path.name))
    if plan.is_empty:
        print(t("term.nothing"))
    else:
        print(t("term.summary", moves=len(plan.moves), removals=len(plan.removals)))
        if ask(t("term.ask_clean")).lower() in YES:
            outcome = apply_plan(plan)
            History().add(Record.from_outcome(outcome))
            print(t("term.done"))
        else:
            print(t("term.cancelled"))

    if ask(t("term.ask_watch")).lower() in YES:
        from sprzatacz.watcher import watch

        print(t("term.watching"))
        watch(root, options)


def smoke_test() -> None:
    """CI: czy spakowana aplikacja ma wszystkie moduły, czcionki i ikony (bez otwierania okna)."""
    ensure_console()
    try:
        import tkinter

        import customtkinter
        from watchdog.observers import Observer

        import sprzatacz.gui.app  # noqa: F401
        import sprzatacz.watcher  # noqa: F401
        import sprzatacz.updates  # noqa: F401
        from send2trash import send2trash  # noqa: F401  # kosz zamiast trwałego kasowania
        import certifi

        if not os.path.exists(certifi.where()):
            raise RuntimeError("Brak certyfikatów certifi (sprawdzanie aktualizacji)")
        from sprzatacz.gui.style import ASSETS
        from sprzatacz.gui.tk_fonts import FONT_DIR, load_fonts

        fonts = sorted(FONT_DIR.glob("*.ttf"))
        missing = [name for name in ("icon-32.png", "icon-64.png", "icon.ico") if not (ASSETS / name).is_file()]
        if len(fonts) < 4 or missing:
            raise SystemExit(f"Brak plików w paczce: czcionki={len(fonts)}, ikony={missing}")
        print("Tcl/Tk", tkinter.Tcl().eval("info patchlevel"), "· customtkinter", customtkinter.__version__)
        print("watchdog:", type(Observer()).__name__)
        print("czcionki:", ", ".join(f.name for f in fonts), "· zarejestrowane:", load_fonts())
    except Exception:
        traceback.print_exc()
        sys.exit(1)
    sys.exit(0)


# macOS przy starcie z Findera mógł kiedyś dopisywać -psn_…; to nie są nasze argumenty.
args = [arg for arg in sys.argv[1:] if not arg.startswith("-psn_")]

if os.environ.get("SMOKE_TEST"):
    smoke_test()

from sprzatacz.gui import apply_hub_args  # noqa: E402

hub = apply_hub_args(args)  # SmileyyHub: --language zapisany, --settings otwiera okno
args = hub.rest

if "--terminal" in args:
    ensure_console(new=True)
    try:
        interactive()
    except KeyboardInterrupt:
        pass
    from sprzatacz.i18n import t

    ask(t("term.press_enter"))
elif args and not hub.settings:
    ensure_console()
    from sprzatacz.__main__ import main

    sys.argv = [sys.argv[0], *args]
    main()
else:
    from sprzatacz.gui import run

    run(open_settings=hub.settings)
