"""Punkt startowy wersji do pobrania (PyInstaller).

Z argumentami działa jak `python -m sprzatacz ...` (np. `Sprzatacz --dry-run`).
Bez argumentów, czyli po dwukliku, najpierw pokazuje podgląd zmian i pyta o zgodę,
żeby nic nie zostało przeniesione ani usunięte przez przypadek.
"""
import logging
import os
import sys
from pathlib import Path

from sprzatacz.__main__ import main
from sprzatacz.cleaner import remove_old_installers, sort_folder

YES = ("t", "tak", "y", "yes")


def ask(prompt: str) -> str:
    try:
        return input(prompt).strip()
    except EOFError:
        return ""


def interactive() -> None:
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


if os.environ.get("SMOKE_TEST"):  # CI: czy spakowana aplikacja ma wszystkie moduły
    from watchdog.observers import Observer

    import sprzatacz.watcher  # noqa: F401

    print("watchdog:", type(Observer()).__name__)
    sys.exit(0)

if len(sys.argv) > 1:
    main()
else:
    try:
        interactive()
    except KeyboardInterrupt:
        pass
    ask("\nWciśnij Enter, żeby zamknąć…")
