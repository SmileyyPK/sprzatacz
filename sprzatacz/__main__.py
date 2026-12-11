"""Uruchamianie: python -m sprzatacz [foldery…] [opcje]"""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

from .cleaner import Options
from .i18n import set_language, t
from .rules import RuleError, parse_rule


def use_saved_language() -> None:
    """Terminal speaks the language chosen in the window (English when nothing is saved)."""
    from .settings import Settings

    set_language(Settings.load().language)


def rule_arg(text: str):
    try:
        return parse_rule(text)
    except RuleError as error:
        raise argparse.ArgumentTypeError(str(error)) from error


def parse_args(argv=None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="sprzatacz",
        description=t("cli.description"),
    )
    parser.add_argument(
        "folders",
        nargs="*",
        type=Path,
        metavar="folder",
        help=t("cli.folders"),
    )
    parser.add_argument("--days", type=int, default=30, help=t("cli.days"))
    parser.add_argument("--keep-installers", action="store_true", help=t("cli.keep"))
    parser.add_argument("--duplicates", action="store_true",
                        help=t("cli.duplicates"))
    parser.add_argument("--photos-by-date", action="store_true", help=t("cli.photos"))
    parser.add_argument("--rule", action="append", type=rule_arg, default=[], metavar=t("cli.rule_metavar"),
                        help=t("cli.rule"))
    parser.add_argument("--watch", action="store_true", help=t("cli.watch"))
    parser.add_argument("--dry-run", action="store_true", help=t("cli.dry_run"))
    parser.add_argument("--undo", action="store_true", help=t("cli.undo"))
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
        logging.info(t("cli.nothing_to_undo"))
        return
    outcome = undo(record)
    logging.info(t("cli.undone", n=len(outcome.restored)))
    for path, reason in outcome.skipped:
        logging.info(t("cli.skipped", name=path.name, reason=reason))
    if outcome.trashed:
        logging.info(t("cli.in_trash", n=outcome.trashed))


def main(argv=None) -> None:
    from .gui import apply_hub_args

    hub = apply_hub_args(sys.argv[1:] if argv is None else list(argv))  # SmileyyHub: --settings, --language
    if hub.settings:  # ustawienia są w oknie
        from .gui import run

        run(open_settings=True)
        return
    use_saved_language()
    args = parse_args(hub.rest)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s  %(message)s", datefmt="%H:%M:%S")
    if args.undo:
        run_undo()
        return

    roots = [folder.expanduser().resolve() for folder in (args.folders or [Path.home() / "Downloads"])]
    for root in roots:
        if not root.is_dir():
            raise SystemExit(t("cli.no_folder", path=root))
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
            logging.info(t("log.dry_trash", name=removal.path.name))
        logging.info(t("cli.preview", moves=len(plan.moves), removals=len(plan.removals)))
        return

    outcome = apply_plan(plan)
    History().add(Record.from_outcome(outcome))
    for path, reason in outcome.skipped:
        logging.info(t("cli.skipped", name=path.name, reason=reason))
    logging.info(t("cli.done", moved=len(outcome.moved), removed=len(outcome.removed)))


if __name__ == "__main__":
    main()
