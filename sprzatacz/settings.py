"""Ustawienia okna w pliku JSON: foldery, instalatory, duplikaty, zdjęcia według daty, reguły, język.

macOS:   ~/Library/Application Support/Sprzatacz/settings.json
Windows: %APPDATA%\\Sprzatacz\\settings.json
"""

from __future__ import annotations

import json
import os
import sys
from dataclasses import asdict, dataclass, field, fields
from pathlib import Path
from typing import Optional

from . import APP_NAME
from .cleaner import Options
from .i18n import DEFAULT as DEFAULT_LANGUAGE, normalize as normalize_language
from .rules import Rule, RuleError, make_rule

DAY_CHOICES = (7, 14, 30, 90)


def config_dir() -> Path:
    if sys.platform == "win32":
        base = Path(os.environ.get("APPDATA") or Path.home() / "AppData" / "Roaming")
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support"
    else:
        base = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
    return base / APP_NAME


def default_folder() -> Path:
    downloads = Path.home() / "Downloads"
    return downloads if downloads.is_dir() else Path.home()


@dataclass
class Settings:
    folders: list = field(default_factory=lambda: [str(default_folder())])
    days: int = 30
    delete_installers: bool = True
    duplicates: bool = True
    photos_by_date: bool = False
    rules: list = field(default_factory=list)  # [[wzorzec, folder], …]
    language: str = DEFAULT_LANGUAGE  # "en" (domyślnie) albo "pl"; bez klucza w pliku: angielski

    def folder_paths(self) -> list[Path]:
        return [Path(folder).expanduser() for folder in self.folders]

    def rule_list(self) -> list[Rule]:
        rules = []
        for item in self.rules:
            try:
                rules.append(make_rule(str(item[0]), str(item[1])))
            except (RuleError, IndexError, TypeError):
                continue
        return rules

    def set_rules(self, rules: list[Rule]) -> None:
        self.rules = [[rule.pattern, rule.target] for rule in rules]

    def options(self) -> Options:
        return Options(
            max_age_days=self.days if self.delete_installers else None,
            rules=tuple(self.rule_list()),
            photos_by_date=self.photos_by_date,
            duplicates=self.duplicates,
        )

    @classmethod
    def load(cls, path: Optional[Path] = None) -> "Settings":
        path = path or config_dir() / "settings.json"
        try:
            data = json.loads(path.read_text("utf-8"))
        except (OSError, ValueError):
            return cls()
        if not isinstance(data, dict):
            return cls()
        settings = cls()
        known = {f.name for f in fields(cls)}
        for key, value in data.items():
            if key in known and isinstance(value, type(getattr(settings, key))):
                setattr(settings, key, value)
        settings.folders = [str(f) for f in settings.folders if isinstance(f, str) and f.strip()]
        if not settings.folders:
            settings.folders = [str(default_folder())]
        if settings.days not in DAY_CHOICES:
            settings.days = 30
        settings.set_rules(settings.rule_list())
        settings.language = normalize_language(settings.language)
        return settings

    def save(self, path: Optional[Path] = None) -> None:
        path = path or config_dir() / "settings.json"
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            tmp = path.with_suffix(".tmp")
            tmp.write_text(json.dumps(asdict(self), ensure_ascii=False, indent=2), "utf-8")
            tmp.replace(path)
        except OSError:
            pass
