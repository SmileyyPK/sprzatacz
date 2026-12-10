"""Uruchamianie: python -m sprzatacz [foldery…] [opcje]"""

from __future__ import annotations

import argparse
import logging
from pathlib import Path

from .cleaner import Options
from .rules import RuleError, parse_rule


def rule_arg(text: str):
    try:
        return parse_rule(text)
    except RuleError as error:
        raise argparse.ArgumentTypeError(str(error)) from error


def parse_args(argv=None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="sprzatacz",
        description="Porządkuje foldery (np. Pobrane i Pulpit): sortuje pliki według typu i własnych reguł, "
                    "stare instalatory i duplikaty wyrzuca do kosza. Każde sprzątanie da się cofnąć (--undo).",
    )
    parser.add_argument(
        "folders",
        nargs="*",
        type=Path,
        metavar="folder",
        help="foldery do sprzątania (domyślnie ~/Downloads)",
    )
    parser.add_argument("--days", type=int, default=30, help="po ilu dniach wyrzucać instalatory (domyślnie 30)")
    parser.add_argument("--keep-installers", action="store_true", help="nie wyrzucaj starych instalatorów")
    parser.add_argument("--duplicates", action="store_true",
                        help="drugie kopie tych samych plików wyrzuć do kosza")
    parser.add_argument("--photos-by-date", action="store_true", help="zdjęcia do Zdjecia/Rok/Miesiąc")
    parser.add_argument("--rule", action="append", type=rule_arg, default=[], metavar="WZORZEC=FOLDER",
                        help='własna reguła, np. --rule "faktura*.pdf=Dokumenty/Faktury" (można kilka)')
    parser.add_argument("--watch", action="store_true", help="działaj w tle i sprzątaj na bieżąco")
    parser.add_argument("--dry-run", action="store_true", help="tylko pokaż, co by się stało")
    parser.add_argument("--undo", action="store_true", help="cofnij ostatnie sprzątanie")
    return parser.parse_args(argv)


def options_from(args: argparse.Namespace) -> Options:
    return Options(
        max_age_days=None if args.keep_installers else args.days,
        rules=tuple(args.rule),
        photos_by_date=args.photos_by_date,
        duplicates=args.duplicates,
    )


def run_undo() -> None:
    from .history import History, undo

    history = History()
    record = history.pop()
    if record is None:
        logging.info("Nie ma czego cofać.")
        return
    outcome = undo(record)
    logging.info("Cofnięto: %d plików wróciło na miejsce.", len(outcome.restored))
    for path, reason in outcome.skipped:
        logging.info("Pominięto %s — %s", path.name, reason)
    if outcome.trashed:
        logging.info("%d plików jest w koszu — przywróć je z kosza, jeśli ich potrzebujesz.", outcome.trashed)


def main(argv=None) -> None:
    args = parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s  %(message)s", datefmt="%H:%M:%S")
    if args.undo:
        run_undo()
        return

    roots = [folder.expanduser().resolve() for folder in (args.folders or [Path.home() / "Downloads"])]
    for root in roots:
        if not root.is_dir():
            raise SystemExit(f"Folder nie istnieje: {root}")
    options = options_from(args)

    from .history import History, Record

    if args.watch:
        from .watcher import watch  # watchdog potrzebny tylko w tym trybie

        watch(roots, options, args.dry_run, history=None if args.dry_run else History())
        return

    from .plan import apply_plan, make_plan

    plan = make_plan(roots, options)
    if args.dry_run:
        for move in plan.moves:
            logging.info("[dry-run] %s -> %s/", move.source.name, move.category)
        for removal in plan.removals:
            logging.info("[dry-run] Do kosza: %s", removal.path.name)
        logging.info("Podgląd: do przeniesienia %d, do kosza %d.", len(plan.moves), len(plan.removals))
        return

    outcome = apply_plan(plan)
    History().add(Record.from_outcome(outcome))
    for path, reason in outcome.skipped:
        logging.info("Pominięto %s — %s", path.name, reason)
    logging.info("Gotowe: przeniesiono %d, do kosza %d. Cofnięcie: python -m sprzatacz --undo",
                 len(outcome.moved), len(outcome.removed))


if __name__ == "__main__":
    main()
