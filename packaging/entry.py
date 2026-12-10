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

YES = ("t", "tak", "y", "yes")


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
    from sprzatacz.cleaner import remove_old_installers, sort_folder

    logging.basicConfig(level=logging.INFO, format="   %(message)s", stream=sys.stdout)
    print("=" * 56)
    print("  🧹 Sprzątacz – porządek w folderze Pobrane")
    print("=" * 56)
    default = Path.home() / "Downloads"
    answer = ask(f"\nFolder do sprzątania [Enter = {default}]: ").strip('"').strip("'")
    root = Path(answer).expanduser() if answer else default
    if not root.is_dir():
        print(f"Folder nie istnieje: {root}")
        return
    days_text = ask("Po ilu dniach usuwać stare instalatory? [Enter = 30]: ")
    days = int(days_text) if days_text.isdigit() else 30

    print("\nPodgląd – na razie niczego nie zmieniam:\n")
    moved = sort_folder(root, dry_run=True)
    removed = remove_old_installers(root, days, dry_run=True)
    if not moved and not removed:
        print("\nNic do zrobienia – folder jest już w porządku ✨")
    else:
        print(f"\nDo przeniesienia: {moved}, do usunięcia (instalatory > {days} dni): {removed}")
        if ask("Posprzątać teraz? [t/N]: ").lower() in YES:
            sort_folder(root)
            remove_old_installers(root, days)
            print("\nGotowe! ✅")
        else:
            print("Anulowano – nic nie zostało zmienione.")

    if ask("\nPilnować porządku w tle, dopóki to okno jest otwarte? [t/N]: ").lower() in YES:
        from sprzatacz.watcher import watch

        print("Działam w tle. Zamknij okno albo wciśnij Ctrl+C, żeby zakończyć.")
        watch(root, days)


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

if "--terminal" in args:
    ensure_console(new=True)
    try:
        interactive()
    except KeyboardInterrupt:
        pass
    ask("\nWciśnij Enter, żeby zamknąć…")
elif args:
    ensure_console()
    from sprzatacz.__main__ import main

    sys.argv = [sys.argv[0], *args]
    main()
else:
    from sprzatacz.gui import run

    run()
