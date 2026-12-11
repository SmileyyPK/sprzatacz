"""Okno aplikacji: podgląd zmian, zgoda, sprzątanie, cofanie i pilnowanie folderów w tle.

Zasada jak w wersji terminalowej: najpierw podgląd (niczego nie zmienia), potem pytanie
o zgodę i dopiero wtedy przenoszenie/kosz — dokładnie tego, co było w podglądzie.
Każde sprzątanie trafia do dziennika, więc przycisk „Cofnij” odwraca je jednym kliknięciem.
"""

from __future__ import annotations

import logging
import os
import queue
import subprocess
import sys
import threading
import time
import tkinter as tk
import webbrowser
from pathlib import Path
from tkinter import filedialog
from typing import Optional

import customtkinter as ctk

from .. import APP_NAME, REPO, __version__, updates
from ..categories import INSTALLERS
from ..history import History, Record, UndoOutcome, undo
from ..i18n import LANGUAGE_NAMES, LANGUAGES, category_label, get_language, set_language, t, tn
from ..plan import DUPLICATE, Move, Outcome, Plan, Removal, apply_plan, make_plan
from ..rules import Rule, RuleError, make_rule
from ..settings import DAY_CHOICES, Settings
from ..watcher import BackgroundWatcher
from . import style as st
from .texts import badge, display_path, files, human_size, relative_folder, shorten
from .tk_fonts import load_fonts

IS_MAC = sys.platform == "darwin"
MOD_KEY = "Command" if IS_MAC else "Control"  # nazwa modyfikatora w tkinterze
MOD_LABEL = "⌘" if IS_MAC else "Ctrl+"
MAX_ROWS = 150  # dłuższej listy nie rysujemy w całości — podsumowanie i tak liczy wszystko
NAME_LIMIT = 54
UPDATE_EVERY_MS = 24 * 60 * 60 * 1000  # przy pilnowaniu w tle okno bywa otwarte całymi dniami

log = logging.getLogger("sprzatacz")


class _QueueLogHandler(logging.Handler):
    """Przekazuje komunikaty z wątków (np. pilnowania w tle) do okna przez kolejkę."""

    def __init__(self, events: queue.Queue) -> None:
        super().__init__(logging.INFO)
        self.events = events

    def emit(self, record: logging.LogRecord) -> None:
        self.events.put(("log", record.getMessage()))


def open_in_file_manager(path: Path) -> None:
    if sys.platform == "win32":
        os.startfile(str(path))  # type: ignore[attr-defined]
    elif IS_MAC:
        subprocess.Popen(["open", str(path)])
    else:
        subprocess.Popen(["xdg-open", str(path)])


class ConfirmDialog(ctk.CTkToplevel):
    """Okno potwierdzenia w stylu aplikacji. ask() zwraca True dopiero po kliknięciu przycisku zgody."""

    def __init__(self, parent: ctk.CTk, title: str, lines: list[tuple[str, str]], note: str,
                 confirm: str) -> None:
        super().__init__(parent, fg_color=st.BG)
        self.result = False
        self.withdraw()
        self.title("Sprzątacz")
        self.resizable(False, False)
        self.transient(parent)
        st.prepare_window(self)

        body = tk.Frame(self, bg=st.BG)
        body.pack(fill="both", expand=True, padx=30, pady=(26, 24))

        tk.Frame(body, bg=st.RED, width=28, height=2).pack(anchor="w", pady=(0, 9))
        st.label(body, t("confirm.overline"), 11, st.DIM, mono_font=True).pack(anchor="w")
        heading = tk.Frame(body, bg=st.BG)
        heading.pack(anchor="w", pady=(8, 18))
        st.label(heading, title, 26, st.TEXT, bold=True).pack(side="left")
        st.label(heading, "?", 26, st.RED, bold=True).pack(side="left")

        for kind, text in lines:
            row = tk.Frame(body, bg=st.BG)
            row.pack(fill="x", pady=4)
            danger = kind == "remove"
            mark = {"move": "→", "remove": "×", "watch": "↻", "undo": "↶", "trash": "⌫"}.get(kind, "·")
            ctk.CTkLabel(row, text=mark, width=30, height=30, corner_radius=9,
                         fg_color=st.RED_SOFT if danger else st.ICON_BG,
                         text_color=st.RED if danger else st.MUTED,
                         font=st.ctk_font(17 if danger else 15, bold=True, mono_font=True)).pack(side="left")
            st.label(row, text, 14, st.ERROR if danger else st.TEXT, wraplength=360,
                     justify="left").pack(side="left", padx=(12, 0))

        st.label(body, note, 12, st.DIM, wraplength=400, justify="left").pack(anchor="w", pady=(16, 0))

        buttons = tk.Frame(body, bg=st.BG)
        buttons.pack(fill="x", pady=(24, 0))
        confirm_button = st.primary_button(buttons, confirm, lambda: self._close(True), width=0, height=40)
        confirm_button.pack(side="right")
        confirm_button.configure(width=max(150, 18 + 9 * len(confirm)))
        st.ghost_button(buttons, t("confirm.cancel"), lambda: self._close(False), width=100, height=40,
                        size=14).pack(side="right", padx=(0, 10))

        self.bind("<Escape>", lambda _e: self._close(False))
        self.protocol("WM_DELETE_WINDOW", lambda: self._close(False))

        # Wyśrodkowanie nad oknem głównym.
        self.update_idletasks()
        width, height = self.winfo_reqwidth(), self.winfo_reqheight()
        x = parent.winfo_rootx() + (parent.winfo_width() - width) // 2
        y = parent.winfo_rooty() + max(60, (parent.winfo_height() - height) // 3)
        self.geometry(f"+{max(0, x)}+{max(0, y)}")
        self.deiconify()
        self.lift()
        self.focus_force()
        self.after(30, self._grab)

    def _grab(self) -> None:
        try:
            self.grab_set()
        except tk.TclError:  # okno jeszcze niewidoczne — spróbuj za chwilę
            self.after(30, self._grab)

    def _close(self, result: bool) -> None:
        self.result = result
        try:
            self.grab_release()
        except tk.TclError:
            pass
        self.destroy()

    @classmethod
    def ask(cls, parent: ctk.CTk, title: str, lines: list[tuple[str, str]], note: str, confirm: str) -> bool:
        dialog = cls(parent, title, lines, note, confirm)
        parent.wait_window(dialog)
        return dialog.result


class RulesDialog(ctk.CTkToplevel):
    """Własne reguły: wzorzec nazwy → folder. ask() zwraca nową listę albo None (Anuluj)."""

    def __init__(self, parent: ctk.CTk, rules: list[Rule]) -> None:
        super().__init__(parent, fg_color=st.BG)
        self.rules = list(rules)
        self.result: Optional[list[Rule]] = None
        self.withdraw()
        self.title(t("app.rules_title"))
        self.resizable(False, False)
        self.transient(parent)
        st.prepare_window(self)

        body = tk.Frame(self, bg=st.BG)
        body.pack(fill="both", expand=True, padx=30, pady=(26, 24))
        tk.Frame(body, bg=st.RED, width=28, height=2).pack(anchor="w", pady=(0, 9))
        st.label(body, t("rules.overline"), 11, st.DIM, mono_font=True).pack(anchor="w")
        heading = tk.Frame(body, bg=st.BG)
        heading.pack(anchor="w", pady=(8, 6))
        st.label(heading, t("rules.heading"), 26, st.TEXT, bold=True).pack(side="left")
        st.label(heading, ".", 26, st.RED, bold=True).pack(side="left")
        st.label(body, t("rules.intro"), 12, st.MUTED, wraplength=500, justify="left").pack(anchor="w", pady=(0, 14))

        self.list = st.card(body)
        self.list.pack(fill="x")

        add = tk.Frame(body, bg=st.BG)
        add.pack(fill="x", pady=(14, 0))
        self.pattern = st.entry(add, t("rules.pattern_hint"), width=196)
        self.pattern.pack(side="left")
        st.label(add, "→", 16, st.RED, bold=True, mono_font=True).pack(side="left", padx=10)
        self.target = st.entry(add, t("rules.target_hint"), width=196)
        self.target.pack(side="left")
        st.primary_button(add, t("rules.add"), self._add, width=84, height=36).pack(side="right")
        self.error = st.label(body, "", 12, st.ERROR, anchor="w", justify="left", wraplength=500)
        self.error.pack(fill="x", pady=(8, 0))
        st.label(body, t("rules.help"), 11, st.DIM, wraplength=500, justify="left").pack(anchor="w", pady=(6, 0))

        buttons = tk.Frame(body, bg=st.BG)
        buttons.pack(fill="x", pady=(22, 0))
        st.primary_button(buttons, t("rules.save"), lambda: self._close(True), width=120, height=40).pack(side="right")
        st.ghost_button(buttons, t("confirm.cancel"), lambda: self._close(False), width=100, height=40,
                        size=14).pack(side="right", padx=(0, 10))

        self._render()
        for field in (self.pattern, self.target):
            field.bind("<Return>", lambda _e: self._add())
        self.bind("<Escape>", lambda _e: self._close(False))
        self.protocol("WM_DELETE_WINDOW", lambda: self._close(False))

        self.update_idletasks()
        width, height = self.winfo_reqwidth(), self.winfo_reqheight()
        x = parent.winfo_rootx() + (parent.winfo_width() - width) // 2
        y = parent.winfo_rooty() + max(60, (parent.winfo_height() - height) // 3)
        self.geometry(f"+{max(0, x)}+{max(0, y)}")
        self.deiconify()
        self.lift()
        self.focus_force()
        self.after(30, self._grab)
        self.after(60, self.pattern.focus_set)

    def _render(self) -> None:
        for child in self.list.winfo_children():
            child.destroy()
        inner = tk.Frame(self.list, bg=st.PANEL)
        inner.pack(fill="x", padx=14, pady=10)
        if not self.rules:
            st.label(inner, t("rules.empty"), 13, st.DIM, st.PANEL,
                     anchor="w").pack(fill="x", pady=6)
            return
        for index, rule in enumerate(self.rules):
            row = tk.Frame(inner, bg=st.PANEL)
            row.pack(fill="x", pady=2)
            st.label(row, f"{index + 1:>2}", 11, st.RED, st.PANEL, mono_font=True).pack(side="left", padx=(0, 10))
            st.label(row, shorten(rule.pattern, 24), 13, st.TEXT, st.PANEL, bold=True,
                     mono_font=True).pack(side="left")
            st.label(row, "  →  ", 13, st.DIM, st.PANEL, mono_font=True).pack(side="left")
            st.label(row, shorten(rule.target, 30), 13, st.MUTED, st.PANEL, mono_font=True).pack(side="left")
            st.ghost_button(row, "×", lambda i=index: self._remove(i), width=30, height=26, size=13,
                            bg=st.PANEL).pack(side="right")

    def _add(self) -> None:
        try:
            rule = make_rule(self.pattern.get(), self.target.get())
        except RuleError as error:
            self.error.configure(text=str(error))
            return
        if rule in self.rules:
            self.error.configure(text=t("rules.exists"))
            return
        self.rules.append(rule)
        self.error.configure(text="")
        self.pattern.delete(0, "end")
        self.target.delete(0, "end")
        self._render()
        self.pattern.focus_set()

    def _remove(self, index: int) -> None:
        del self.rules[index]
        self._render()

    def _grab(self) -> None:
        try:
            self.grab_set()
        except tk.TclError:
            self.after(30, self._grab)

    def _close(self, save: bool) -> None:
        if save and (self.pattern.get().strip() or self.target.get().strip()):
            self._add()  # wpisana, ale niedodana reguła — dodaj albo pokaż błąd
            if self.error.cget("text"):
                return
        self.result = self.rules if save else None
        try:
            self.grab_release()
        except tk.TclError:
            pass
        self.destroy()

    @classmethod
    def ask(cls, parent: ctk.CTk, rules: list[Rule]) -> Optional[list[Rule]]:
        dialog = cls(parent, rules)
        parent.wait_window(dialog)
        return dialog.result


class App(ctk.CTk):
    def __init__(self, folder: Optional[Path] = None, settings: Optional[Settings] = None,
                 history: Optional[History] = None) -> None:
        super().__init__(fg_color=st.BG)
        st.init_scaling(self)
        st.prepare_window(self)
        self.title("Sprzątacz")
        self.geometry("780x860")
        self.minsize(680, 720)
        if not getattr(sys, "frozen", False) and IS_MAC:
            # Uruchomienie ze źródeł: ikona w Docku zamiast piórka Tk (w .app robi to paczka).
            self._dock_icon = tk.PhotoImage(file=str(st.ASSETS / "icon-256.png"))
            self.iconphoto(True, self._dock_icon)

        self.settings = settings if settings is not None else Settings.load()
        set_language(self.settings.language)
        if folder is not None:
            self.settings.folders = [str(folder)]
        self.history = history if history is not None else History()
        self.roots = [path.expanduser().resolve() for path in self.settings.folder_paths()]
        self.days = self.settings.days if self.settings.days in DAY_CHOICES else 30
        self.delete_var = tk.BooleanVar(value=self.settings.delete_installers)
        self.duplicates_var = tk.BooleanVar(value=self.settings.duplicates)
        self.photos_var = tk.BooleanVar(value=self.settings.photos_by_date)
        self.watch_var = tk.BooleanVar(value=False)
        self.plan: Optional[Plan] = None
        self.watcher: Optional[BackgroundWatcher] = None
        self.worker: Optional[threading.Thread] = None
        self.stop_work = threading.Event()
        self.events: queue.Queue = queue.Queue()
        self.busy = False
        self.showing_result = False
        self._refresh_job: Optional[str] = None
        self._last_refresh = 0.0
        self._update_release: Optional[updates.Release] = None
        self._update_skipped = ""

        self._log_handler = _QueueLogHandler(self.events)
        log.setLevel(logging.INFO)
        log.addHandler(self._log_handler)

        self._build()
        self.refresh()
        self.after(120, self._poll)

        self.protocol("WM_DELETE_WINDOW", self.close)
        self.bind(f"<{MOD_KEY}-r>", lambda _e: self.refresh())
        self.bind(f"<{MOD_KEY}-o>", lambda _e: self.add_folder())
        self.bind(f"<{MOD_KEY}-z>", lambda _e: self.ask_undo())
        self.bind("<FocusIn>", self._on_focus, add="+")
        if IS_MAC:
            self.createcommand("tk::mac::Quit", self.close)  # ⌘Q też zatrzymuje pilnowanie
        if updates.auto_check_allowed():
            self.after(3000, self._check_updates)

    # ---------- budowa okna ----------

    def _build(self) -> None:
        self._build_header()
        self._build_update_bar()
        tk.Frame(self, bg=st.LINE, height=1).pack(fill="x")
        self._build_footer()
        self._build_actions()
        tk.Frame(self, bg=st.LINE, height=1).pack(side="bottom", fill="x")

        body = tk.Frame(self, bg=st.BG)
        body.pack(fill="both", expand=True, padx=30, pady=(20, 18))
        self._build_folders(body)
        self._build_options(body)
        self._build_preview(body)

    def _build_header(self) -> None:
        head = tk.Frame(self, bg=st.BG)
        head.pack(fill="x", padx=30, pady=(16, 14))
        self._icon = st.icon_image(32)
        tk.Label(head, image=self._icon, bg=st.BG, bd=0).pack(side="left")
        title = tk.Frame(head, bg=st.BG)
        title.pack(side="left", padx=(12, 0))
        st.label(title, "Sprzątacz", 24, st.TEXT, bold=True).pack(side="left")
        st.label(title, ".", 24, st.RED, bold=True).pack(side="left")
        st.label(head, t("app.tagline"), 11, st.DIM, mono_font=True).pack(side="right")

    def _build_update_bar(self) -> None:
        """Pasek „nowa wersja”: pokazywany dopiero, gdy GitHub ma nowsze wydanie."""
        self._update_host = tk.Frame(self, bg=st.BG)
        self._update_host.pack(fill="x", padx=30)
        self.update_bar = ctk.CTkFrame(self._update_host, fg_color=st.RED_SOFT, border_width=1,
                                       border_color=st.RED_LINE, corner_radius=12, bg_color=st.BG)
        self.update_text = ctk.CTkLabel(self.update_bar, text="", font=st.ctk_font(13, bold=True),
                                        text_color=st.TEXT, anchor="w")
        self.update_text.pack(side="left", padx=(16, 6), pady=8)
        ctk.CTkButton(self.update_bar, text=t("update.later"), command=self._skip_update, width=72, height=28,
                      corner_radius=14, fg_color="transparent", hover_color=st.PANEL2, text_color=st.MUTED,
                      font=st.ctk_font(12, bold=True)).pack(side="right", padx=(0, 10))
        ctk.CTkButton(self.update_bar, text=t("update.download"), command=self._download_update, width=82, height=28,
                      corner_radius=14, fg_color=st.RED, hover_color=st.RED_HOVER, text_color=st.INK,
                      font=st.ctk_font(12, bold=True)).pack(side="right", padx=(0, 4))

    def _build_folders(self, parent: tk.Frame) -> None:
        section, _ = st.section_label(parent, "01", t("section.folders"))
        section.pack(fill="x")
        box = st.card(parent)
        box.pack(fill="x", pady=(10, 18))
        inner = tk.Frame(box, bg=st.PANEL)
        inner.pack(fill="x", padx=18, pady=13)
        self.folder_rows = tk.Frame(inner, bg=st.PANEL)
        self.folder_rows.pack(fill="x")
        bottom = tk.Frame(inner, bg=st.PANEL)
        bottom.pack(fill="x", pady=(8, 0))
        self.add_button = st.ghost_button(bottom, t("folders.add"), self.add_folder, width=124, height=30,
                                          size=12, bg=st.PANEL)
        self.add_button.pack(side="right")
        st.label(bottom, t("folders.note"), 12, st.DIM,
                 st.PANEL, anchor="w").pack(side="left", fill="x")
        self.remove_buttons: list[ctk.CTkButton] = []
        self._show_folders()

    def _build_options(self, parent: tk.Frame) -> None:
        section, _ = st.section_label(parent, "02", t("section.rules"))
        section.pack(fill="x")
        box = st.card(parent)
        self.options_card = box  # SmileyyHub --settings: tę kartę podświetlamy
        box.pack(fill="x", pady=(10, 18))
        inner = tk.Frame(box, bg=st.PANEL)
        inner.pack(fill="x", padx=18, pady=13)

        row = tk.Frame(inner, bg=st.PANEL)
        row.pack(fill="x")
        self.delete_switch = st.switch(row, t("opt.installers"), self.delete_var, self._on_delete_toggle,
                                       bg=st.PANEL)
        self.delete_switch.pack(side="left")
        self.days_picker = st.Segmented(row, DAY_CHOICES, self.days, self._on_days, bg=st.PANEL)
        self.days_picker.pack(side="left", padx=(14, 0))
        self.days_unit = st.label(row, t("opt.days"), 14, st.TEXT, st.PANEL, bold=True)
        self.days_unit.pack(side="left", padx=(10, 0))

        row = tk.Frame(inner, bg=st.PANEL)
        row.pack(fill="x", pady=(12, 0))
        self.duplicates_switch = st.switch(row, t("opt.duplicates"), self.duplicates_var, self._on_option,
                                           bg=st.PANEL)
        self.duplicates_switch.pack(side="left")
        self.photos_switch = st.switch(row, t("opt.photos"), self.photos_var, self._on_option,
                                       bg=st.PANEL)
        self.photos_switch.pack(side="left", padx=(28, 0))
        self.rules_button = st.ghost_button(row, t("opt.rules"), self.edit_rules, width=150, height=30, size=12,
                                            bg=st.PANEL)
        self.rules_button.pack(side="right")

        row = tk.Frame(inner, bg=st.PANEL)
        row.pack(fill="x", pady=(12, 0))
        st.label(row, t("opt.language"), 14, st.TEXT, st.PANEL, bold=True).pack(side="left")
        self.language_picker = st.Segmented(row, LANGUAGES, get_language(), self.change_language, bg=st.PANEL,
                                            labels=LANGUAGE_NAMES, button_width=76)
        self.language_picker.pack(side="left", padx=(14, 0))
        self._show_rules_note()
        self._paint_days()

    def _build_preview(self, parent: tk.Frame) -> None:
        section, self.preview_title = st.section_label(parent, "03", t("section.preview"))
        section.pack(fill="x")
        self.refresh_button = st.ghost_button(section.row, t("preview.refresh"), self.refresh, width=84, height=28,
                                              size=12)
        self.refresh_button.pack(side="right")

        self.chips = st.Flow(parent)
        self.list = ctk.CTkScrollableFrame(parent, fg_color=st.PANEL, border_width=1, border_color=st.LINE,
                                           corner_radius=14, scrollbar_button_color=st.LINE2,
                                           scrollbar_button_hover_color=st.DIM)
        self.message = st.card(parent)
        self._preview_parent = parent

    def _build_actions(self) -> None:
        bar = tk.Frame(self, bg=st.BG)
        bar.pack(side="bottom", fill="x", padx=30, pady=(16, 18))
        self.clean_button = st.primary_button(bar, t("clean.button"), self.ask_clean)
        self.clean_button.pack(side="right")
        self.undo_button = st.ghost_button(bar, t("undo.button"), self.ask_undo, width=96, height=44, size=14)
        self.undo_button.pack(side="right", padx=(0, 10))

        left = tk.Frame(bar, bg=st.BG)
        left.pack(side="left", fill="x", expand=True)
        self.watch_switch = st.switch(left, t("watch.switch"), self.watch_var, self.toggle_watch)
        self.watch_switch.pack(anchor="w")
        status = tk.Frame(left, bg=st.BG)
        status.pack(anchor="w", pady=(6, 0))
        self.status_dot = st.label(status, "●", 10, st.OK)
        self.status = st.label(status, "", 11, st.DIM, mono_font=True, anchor="w")
        self.status.pack(side="left")
        self._show_idle_status()

    def _build_footer(self) -> None:
        foot = tk.Frame(self, bg=st.BG2)
        foot.pack(side="bottom", fill="x")
        tk.Frame(foot, bg=st.LINE, height=1).pack(fill="x")
        inner = tk.Frame(foot, bg=st.BG2)
        inner.pack(fill="x", padx=30, pady=9)
        # numer wersji: kliknięcie sprawdza aktualizacje
        self.version_label = st.label(inner, f"v{__version__}", 11, st.DIM, st.BG2, mono_font=True, cursor="hand2")
        self.version_label.pack(side="left")
        self.version_label.bind("<Button-1>", lambda _e: self._check_updates(manual=True))
        self.version_label.bind("<Enter>", lambda _e: self.version_label.configure(fg=st.RED))
        self.version_label.bind("<Leave>", lambda _e: self.version_label.configure(fg=st.DIM))
        st.label(inner, t("footer.shortcuts", mod=MOD_LABEL), 11,
                 st.DIM, st.BG2, mono_font=True).pack(side="left")
        st.label(inner, t("footer.note"), 11, st.DIM, st.BG2,
                 mono_font=True).pack(side="right")

    # ---------- aktualizacje ----------

    def _check_updates(self, manual: bool = False) -> None:
        """Pyta GitHuba w tle; wynik odbiera pętla okna (tkinter nie lubi innych wątków)."""
        if manual:
            self.version_label.configure(text=t("update.checking"))
        box: list = []
        updates.check_in_background(REPO, APP_NAME, __version__, lambda found, error: box.append((found, error)))

        def poll() -> None:
            if not box:
                self.after(300, poll)
                return
            found, error = box[0]
            if found and (manual or found.version != self._update_skipped):
                self._show_update(found)
            if manual:
                self.version_label.configure(text=f"v{__version__}")
                if not found:
                    self._set_status(error or t("update.latest", version=__version__))
            else:
                self.after(UPDATE_EVERY_MS, self._check_updates)

        self.after(300, poll)

    def _show_update(self, release: updates.Release) -> None:
        self._update_release = release
        self.update_text.configure(text=t("update.available", version=release.version))
        if not self.update_bar.winfo_ismapped():
            self.update_bar.pack(fill="x", pady=(0, 14))

    def _download_update(self) -> None:
        if self._update_release:
            webbrowser.open(self._update_release.download_url)
        self.update_bar.pack_forget()

    def _skip_update(self) -> None:
        if self._update_release:
            self._update_skipped = self._update_release.version
        self.update_bar.pack_forget()

    # ---------- drobne elementy ----------

    def _show_folders(self) -> None:
        self._clear(self.folder_rows)
        self.remove_buttons = []
        for root in self.roots:
            row = tk.Frame(self.folder_rows, bg=st.PANEL)
            row.pack(fill="x", pady=2)
            if len(self.roots) > 1:
                button = st.ghost_button(row, "×", lambda r=root: self.remove_folder(r), width=30, height=26,
                                         size=13, bg=st.PANEL)
                button.pack(side="right")
                self.remove_buttons.append(button)
            st.label(row, "▸", 12, st.RED, st.PANEL, mono_font=True).pack(side="left", padx=(0, 10))
            st.label(row, shorten(display_path(root), 58), 14, st.TEXT, st.PANEL, mono_font=True,
                     anchor="w").pack(side="left", fill="x")

    def _show_rules_note(self) -> None:
        rules = self.settings.rule_list()
        self.rules_button.configure(text=t("opt.rules_count", n=len(rules)) if rules else t("opt.rules"))

    def _save_settings(self) -> None:
        self.settings.folders = [str(root) for root in self.roots]
        self.settings.days = self.days
        self.settings.delete_installers = bool(self.delete_var.get())
        self.settings.duplicates = bool(self.duplicates_var.get())
        self.settings.photos_by_date = bool(self.photos_var.get())
        self.settings.language = get_language()
        self.settings.save()

    def _clean_options(self):
        self._save_settings()
        return self.settings.options()

    def _show_idle_status(self) -> None:
        self.status_dot.pack_forget()
        self.status.configure(text=t("status.idle"))

    def _set_status(self, text: str, dot: bool = False) -> None:
        if dot:
            self.status_dot.pack(side="left", padx=(0, 7), before=self.status)
        else:
            self.status_dot.pack_forget()
        self.status.configure(text=text)

    def _set_settings_enabled(self, enabled: bool) -> None:
        state = "normal" if enabled else "disabled"
        for button in (self.add_button, self.rules_button, *self.remove_buttons):
            button.configure(state=state, border_color=st.LINE2)
        for switch in (self.delete_switch, self.duplicates_switch, self.photos_switch):
            switch.configure(state=state)
        self.language_picker.set_enabled(enabled)
        self._paint_days(enabled)
        self._update_undo_button()

    def _update_undo_button(self) -> None:
        enabled = not self.busy and self.watcher is None and self.history.last() is not None
        self.undo_button.configure(state="normal" if enabled else "disabled", border_color=st.LINE2)

    def _paint_days(self, enabled: bool = True) -> None:
        active = enabled and bool(self.delete_var.get())
        self.days_picker.set_enabled(active)
        self.days_unit.configure(fg=st.TEXT if active else st.DIM)

    def _clear(self, frame: tk.Misc) -> None:
        for child in frame.winfo_children():
            child.destroy()

    # ---------- podgląd ----------

    def refresh(self, force: bool = True) -> None:
        """Liczy plan od nowa (niczego nie zmienia) i pokazuje go w sekcji 03."""
        if self.busy:
            return
        self._last_refresh = time.monotonic()
        self._update_undo_button()
        missing = [root for root in self.roots if not root.is_dir()]
        if missing:
            self._show_problem(t("problem.no_folder"), t("problem.missing", path=display_path(missing[0])))
            return
        try:
            plan = make_plan(self.roots, self._clean_options())
        except (FileNotFoundError, NotADirectoryError) as error:
            self._show_problem(t("problem.no_folder"), str(error))
            return
        except PermissionError:
            hint = t("problem.hint_mac") if IS_MAC else t("problem.hint_other")
            self._show_problem(t("problem.no_access"), hint)
            return
        except OSError as error:
            self._show_problem(t("problem.read_failed"), str(error))
            return

        same = (self.plan is not None and not self.showing_result
                and plan.moves == self.plan.moves and plan.removals == self.plan.removals)
        if same and not force:
            return
        self.plan = plan
        self.showing_result = False
        self._render_plan()

    def _on_focus(self, _event: tk.Event) -> None:
        # Po powrocie do okna (np. z przeglądarki) odświeżamy po cichu — tylko gdy coś się zmieniło.
        if self.busy or self.showing_result or self._refresh_job or time.monotonic() - self._last_refresh < 2:
            return
        self._refresh_job = self.after(300, self._quiet_refresh)

    def _quiet_refresh(self) -> None:
        self._refresh_job = None
        if not self.showing_result:
            self.refresh(force=False)

    def _hide_views(self) -> None:
        self.chips.pack_forget()
        self.list.pack_forget()
        self.message.pack_forget()
        self.chips.clear()
        self._clear(self.list)
        self._clear(self.message)

    def _render_plan(self) -> None:
        plan = self.plan
        assert plan is not None
        self.preview_title.configure(text=t("section.preview"))
        self._hide_views()
        if plan.is_empty:
            self._show_empty()
            st.set_primary_enabled(self.clean_button, False)
            return

        for category, number in plan.counts().items():
            self.chips.add(st.chip(self.chips, category_label(category), number))
        if plan.removals:
            self.chips.add(st.chip(self.chips, t("preview.trash_chip"), len(plan.removals), red=True))
        self.chips.pack(fill="x", pady=(12, 12))
        self.list.pack(fill="both", expand=True)

        rows = 0
        if plan.removals:
            self._group(t("preview.group_trash", size=human_size(plan.removal_bytes)), len(plan.removals), danger=True)
            for removal in plan.removals[:MAX_ROWS]:
                self._removal_row(removal)
                rows += 1
        if plan.moves:
            self._group(t("preview.group_move"), len(plan.moves), top=bool(plan.removals))
            for move in plan.moves[:max(0, MAX_ROWS - rows)]:
                self._move_row(move)
                rows += 1
        hidden = len(plan.moves) + len(plan.removals) - rows
        if hidden > 0:
            st.label(self.list, t("preview.more", files=files(hidden)), 11, st.DIM, st.PANEL,
                     mono_font=True).pack(anchor="w", padx=16, pady=(8, 14))
        st.set_primary_enabled(self.clean_button, True)

    def _group(self, text: str, number: int, danger: bool = False, top: bool = False) -> None:
        row = tk.Frame(self.list, bg=st.PANEL)
        row.pack(fill="x", padx=(12, 6), pady=(18 if top else 8, 4))
        st.label(row, text, 11, st.RED if danger else st.DIM, st.PANEL, mono_font=True).pack(side="left")
        st.label(row, str(number), 11, st.RED if danger else st.DIM, st.PANEL, mono_font=True).pack(side="right")

    def _row(self, ext: str, title: str, subtitle: str, size: int, danger: bool = False) -> None:
        """Wiersz listy: kwadracik z rozszerzeniem, nazwa, co się stanie (mono) i rozmiar."""
        row = tk.Frame(self.list, bg=st.PANEL)
        row.pack(fill="x", padx=(8, 4), pady=1)
        ctk.CTkLabel(row, text=ext, width=36, height=36, corner_radius=9,
                     fg_color=st.RED_SOFT if danger else st.ICON_BG, bg_color=st.PANEL,
                     text_color=st.RED if danger else st.MUTED,
                     font=st.ctk_font(9, bold=True, mono_font=True)).pack(side="left", padx=(4, 12), pady=7)
        st.label(row, human_size(size), 11, st.DIM, st.PANEL, mono_font=True).pack(side="right", padx=(10, 10))
        texts = tk.Frame(row, bg=st.PANEL)
        texts.pack(side="left", fill="x", expand=True)
        st.label(texts, title, 14, st.ERROR if danger else st.TEXT, st.PANEL, bold=True, anchor="w").pack(fill="x")
        st.label(texts, subtitle, 11, st.RED if danger else st.DIM, st.PANEL, mono_font=True,
                 anchor="w").pack(fill="x", pady=(2, 0))

    def _where(self, root: Optional[Path]) -> str:
        """Przy kilku folderach: z którego jest plik (np. „Desktop · ”)."""
        return f"{root.name} · " if root is not None and len(self.roots) > 1 else ""

    def _move_row(self, move: Move) -> None:
        folder = relative_folder(move.destination.parent, move.root) if move.root else move.category
        target = f"{self._where(move.root)}→ {shorten(folder, 40)}/"
        if move.renamed:
            target += shorten(move.destination.name, 30) + t("preview.name_taken")
        self._row(badge(move.source), shorten(move.source.name, NAME_LIMIT), target, move.size)

    def _removal_row(self, removal: Removal) -> None:
        if removal.reason == DUPLICATE and removal.original is not None:
            what = t("preview.duplicate_of", name=shorten(removal.original.name, 34))
        else:
            where = (t("preview.from_folder", folder=INSTALLERS) if removal.path.parent.name == INSTALLERS
                     else t("preview.loose"))
            what = t("preview.installer", age=tn("n.days", removal.age_days), where=where)
        self._row(badge(removal.path), shorten(removal.path.name, NAME_LIMIT), self._where(removal.root) + what,
                  removal.size, danger=True)

    def _show_empty(self) -> None:
        self.message.pack(fill="both", expand=True, pady=(12, 0))
        center = tk.Frame(self.message, bg=st.PANEL)
        center.place(relx=0.5, rely=0.45, anchor="center")
        st.sparkle(center, 64).pack()
        heading = tk.Frame(center, bg=st.PANEL)
        heading.pack(pady=(14, 6))
        st.label(heading, t("preview.tidy"), 24, st.TEXT, st.PANEL, bold=True).pack(side="left")
        st.label(heading, ".", 24, st.RED, st.PANEL, bold=True).pack(side="left")
        where = (shorten(display_path(self.roots[0]), 40) if len(self.roots) == 1
                 else tn("n.folders_in", len(self.roots)))
        st.label(center, t("preview.nothing", where=where), 13, st.MUTED, st.PANEL).pack()

    def _show_problem(self, title: str, text: str) -> None:
        self.plan = None
        self.showing_result = False
        self.preview_title.configure(text=t("section.preview"))
        self._hide_views()
        st.set_primary_enabled(self.clean_button, False)
        self.message.pack(fill="both", expand=True, pady=(12, 0))
        center = tk.Frame(self.message, bg=st.PANEL)
        center.place(relx=0.5, rely=0.45, anchor="center")
        heading = tk.Frame(center, bg=st.PANEL)
        heading.pack(pady=(0, 8))
        st.label(heading, title, 22, st.TEXT, st.PANEL, bold=True).pack(side="left")
        st.label(heading, ".", 22, st.RED, st.PANEL, bold=True).pack(side="left")
        st.label(center, text, 13, st.ERROR, st.PANEL, wraplength=460, justify="center").pack()

    # ---------- sprzątanie ----------

    def _summary_lines(self, plan: Plan) -> list[tuple[str, str]]:
        lines = []
        if plan.moves:
            folders = len(plan.counts())
            lines.append(("move", t("summary.move", files=files(len(plan.moves)),
                                    folders=tn("n.folders_to", folders))))
        if plan.installers:
            size = human_size(sum(r.size for r in plan.installers))
            lines.append(("remove", t("summary.trash", what=tn("n.installers", len(plan.installers)), size=size)))
        if plan.duplicates:
            size = human_size(sum(r.size for r in plan.duplicates))
            lines.append(("remove", t("summary.trash", what=tn("n.duplicates", len(plan.duplicates)), size=size)))
        return lines

    def ask_clean(self) -> None:
        plan = self.plan
        if self.busy or plan is None or plan.is_empty:
            return
        note = t("clean.note_trash") if plan.removals else t("clean.note_move")
        if ConfirmDialog.ask(self, t("clean.title"), self._summary_lines(plan), note, t("clean.button")):
            self._start_cleaning(plan)

    def _set_busy(self, text: str) -> None:
        self.busy = True
        self.stop_work.clear()
        self._set_settings_enabled(False)
        self.refresh_button.configure(state="disabled")
        self.watch_switch.configure(state="disabled")
        self.clean_button.configure(state="disabled", text=text, fg_color=st.RED2)
        self._set_status(t("status.starting"))

    def _start_cleaning(self, plan: Plan) -> None:
        self._set_busy(t("clean.busy"))

        def progress(done: int, total: int, path: Path) -> None:
            self.events.put(("progress", done, total, path.name))

        def work() -> None:
            try:
                outcome = apply_plan(plan, progress, self.stop_work)
                if not self.history.add(Record.from_outcome(outcome)):
                    log.error(t("log.history_failed"))
            except Exception as error:  # nieprzewidziany błąd — okno pokaże komunikat
                self.events.put(("failed", error))
                return
            self.events.put(("done", outcome))

        self.worker = threading.Thread(target=work, name="sprzatacz-clean", daemon=True)
        self.worker.start()

    def _finish_cleaning(self, outcome, error: Optional[BaseException] = None) -> None:
        self.busy = False
        self.worker = None
        self.clean_button.configure(text=t("clean.button"))
        self.refresh_button.configure(state="normal")
        self.watch_switch.configure(state="normal")
        self._set_settings_enabled(self.watcher is None)
        if self.watcher is not None:
            self._set_status(t("status.watching"), dot=True)
        else:
            self._show_idle_status()
        self._update_undo_button()
        if outcome is None:
            self._show_problem(t("problem.failed"), str(error))
            return
        if isinstance(outcome, UndoOutcome):
            self._show_undo_result(outcome)
        else:
            self._show_result(outcome)

    def _result_box(self, title: str) -> tk.Frame:
        self.plan = None
        self.showing_result = True
        self.preview_title.configure(text=t("section.result"))
        self._hide_views()
        st.set_primary_enabled(self.clean_button, False)
        self.message.pack(fill="both", expand=True, pady=(12, 0))
        box = tk.Frame(self.message, bg=st.PANEL)
        box.pack(fill="x", padx=26, pady=(26, 0))

        heading = tk.Frame(box, bg=st.PANEL)
        heading.pack(anchor="w")
        st.label(heading, title, 30, st.TEXT, st.PANEL, bold=True).pack(side="left")
        st.label(heading, ".", 30, st.RED, st.PANEL, bold=True).pack(side="left")
        return box

    def _result_buttons(self, box: tk.Frame, undo_button: bool) -> None:
        buttons = tk.Frame(box, bg=st.PANEL)
        buttons.pack(anchor="w", pady=(22, 0))
        label = t("result.open_folder") if len(self.roots) == 1 else t("result.open_folders")
        st.ghost_button(buttons, label, self.open_folders, width=136, bg=st.PANEL).pack(side="left")
        st.ghost_button(buttons, t("result.new_preview"), self.refresh, width=128, bg=st.PANEL).pack(
            side="left", padx=(10, 0))
        if undo_button and self.history.last() is not None:
            st.ghost_button(buttons, t("result.undo_this"), self.ask_undo, width=168,
                            bg=st.PANEL).pack(side="left", padx=(10, 0))

    def open_folders(self) -> None:
        for root in self.roots:
            if root.is_dir():
                open_in_file_manager(root)

    def _show_result(self, outcome: Outcome) -> None:
        box = self._result_box(t("result.done"))

        parts = []
        if outcome.moved:
            folders = len(outcome.counts())
            parts.append(t("result.moved", files=files(len(outcome.moved)), folders=tn("n.folders_to", folders)))
        if outcome.removed:
            parts.append(t("result.trashed", files=files(len(outcome.removed)),
                           size=human_size(outcome.removed_bytes)))
        if not parts:
            parts.append(t("result.nothing"))
        st.label(box, " ".join(parts), 14, st.MUTED, st.PANEL, wraplength=560, justify="left",
                 anchor="w").pack(fill="x", pady=(8, 16))

        chips = st.Flow(box, bg=st.PANEL)
        chips.pack(fill="x")
        for category, number in outcome.counts().items():
            chips.add(st.chip(chips, category_label(category), number, bg=st.PANEL))
        if outcome.removed:
            chips.add(st.chip(chips, t("preview.trash_chip"), len(outcome.removed), red=True, bg=st.PANEL))

        if outcome.skipped or outcome.cancelled:
            path, reason = outcome.skipped[0] if outcome.skipped else (None, "")
            text = t("result.cancelled") if outcome.cancelled else ""
            if outcome.skipped:
                text += t("result.skipped", files=files(len(outcome.skipped)), name=shorten(path.name, 40),
                          reason=reason)
            st.label(box, text, 12, st.ERROR, st.PANEL, wraplength=560, justify="left",
                     anchor="w").pack(fill="x", pady=(16, 0))

        self._result_buttons(box, undo_button=bool(outcome.moved or outcome.removed))

    # ---------- cofanie ----------

    def ask_undo(self) -> None:
        if self.busy or self.watcher is not None:
            return
        record = self.history.last()
        if record is None:
            self._set_status(t("status.nothing_to_undo"))
            return
        lines = []
        if record.moves:
            lines.append(("undo", t("undo.move_back", files=files(len(record.moves)))))
        if record.created_dirs:
            lines.append(("undo", t("undo.remove_dirs")))
        if record.trashed:
            number = len(record.trashed)
            lines.append(("trash", tn("n.is_waiting", number, files=files(number))))
        when = time.strftime(t("undo.date"), time.localtime(record.when))
        note = t("undo.note", when=when)
        if not ConfirmDialog.ask(self, t("undo.title"), lines, note, t("undo.button")):
            return
        record = self.history.pop()
        if record is None:
            return
        self._set_busy(t("undo.busy"))

        def progress(done: int, total: int, path: Path) -> None:
            self.events.put(("progress", done, total, path.name))

        def work() -> None:
            try:
                outcome = undo(record, progress)
            except Exception as error:
                self.events.put(("failed", error))
                return
            self.events.put(("done", outcome))

        self.worker = threading.Thread(target=work, name="sprzatacz-undo", daemon=True)
        self.worker.start()

    def _show_undo_result(self, outcome: UndoOutcome) -> None:
        box = self._result_box(t("undo.done"))
        restored = len(outcome.restored)
        parts = [tn("n.came_back", restored, files=files(restored)) if restored else t("undo.none_back")]
        if outcome.renamed:
            parts.append(t("undo.renamed", n=outcome.renamed))
        if outcome.trashed:
            parts.append(tn("n.waits", outcome.trashed, files=files(outcome.trashed)))
        st.label(box, " ".join(parts), 14, st.MUTED, st.PANEL, wraplength=560, justify="left",
                 anchor="w").pack(fill="x", pady=(8, 0))
        if outcome.skipped:
            path, reason = outcome.skipped[0]
            st.label(box, t("undo.skipped", files=files(len(outcome.skipped)), name=shorten(path.name, 40), reason=reason),
                     12, st.ERROR, st.PANEL, wraplength=560, justify="left", anchor="w").pack(fill="x", pady=(16, 0))
        self._result_buttons(box, undo_button=False)

    # ---------- ustawienia ----------

    def add_folder(self) -> None:
        if self.busy or self.watcher is not None:
            return
        chosen = filedialog.askdirectory(parent=self, initialdir=str(self.roots[-1] if self.roots else Path.home()),
                                         mustexist=True, title=t("folders.dialog"))
        if not chosen:
            return
        root = Path(chosen).expanduser().resolve()
        if root not in self.roots:
            self.roots.append(root)
            self._show_folders()
        self.refresh()

    def remove_folder(self, root: Path) -> None:
        if self.busy or self.watcher is not None or len(self.roots) < 2:
            return
        self.roots.remove(root)
        self._show_folders()
        self.refresh()

    def edit_rules(self) -> None:
        if self.busy or self.watcher is not None:
            return
        rules = RulesDialog.ask(self, self.settings.rule_list())
        if rules is None:
            return
        self.settings.set_rules(rules)
        self._show_rules_note()
        self.refresh()

    def _on_days(self, days: int) -> None:
        self.days = days
        self.refresh()

    def _on_delete_toggle(self) -> None:
        self._paint_days()
        self.refresh()

    def _on_option(self) -> None:
        self.refresh()

    # ---------- SmileyyHub: --settings ----------

    def show_settings(self) -> None:
        """Ustawienia (instalatory, duplikaty, zdjęcia, reguły, język) są w karcie 02: pokazujemy okno
        i na chwilę podświetlamy tę kartę."""
        self.deiconify()
        self.lift()
        self.focus_force()
        self._blink_settings(6)

    def _blink_settings(self, left: int) -> None:
        if self.options_card.winfo_exists():
            self.options_card.configure(border_color=st.RED if left % 2 == 0 and left > 0 else st.LINE)
        if left > 0:
            self.after(260, lambda: self._blink_settings(left - 1))

    def change_language(self, language: str) -> None:
        """Przełącza język i od razu buduje okno od nowa (ustawienia zapisuje refresh())."""
        if self.busy or self.watcher is not None:
            return
        set_language(language)
        self.settings.language = get_language()
        self._rebuild()

    def _rebuild(self) -> None:
        update_visible = self.update_bar.winfo_ismapped()
        for child in self.winfo_children():
            if not isinstance(child, tk.Toplevel):
                child.destroy()
        self.plan = None
        self.showing_result = False
        self._build()
        if update_visible and self._update_release is not None:
            self._show_update(self._update_release)
        self.refresh()

    # ---------- pilnowanie w tle ----------

    def toggle_watch(self) -> None:
        if not self.watch_var.get():
            self._stop_watcher()
            return
        if self.busy:
            self.watch_var.set(False)
            return
        self.refresh()
        plan = self.plan
        if plan is None:  # folder niedostępny
            self.watch_var.set(False)
            return
        if not plan.is_empty:
            lines = self._summary_lines(plan)
            lines.append(("watch", t("watch.line")))
            note = t("watch.note")
            if plan.installers:
                note += t("watch.note_installers")
            if not ConfirmDialog.ask(self, t("watch.title"), lines, note, t("watch.button")):
                self.watch_var.set(False)
                return
        self.watcher = BackgroundWatcher(self.roots, self._clean_options(), history=self.history)
        self.watcher.start()
        self._set_settings_enabled(False)
        self._set_status(t("status.watching_locked"), dot=True)
        self.after(1500, lambda: self.refresh(force=False))

    def _stop_watcher(self) -> None:
        watcher, self.watcher = self.watcher, None
        if watcher is not None:
            watcher.stop(timeout=3)
        self.watch_var.set(False)
        if not self.busy:
            self._set_settings_enabled(True)
            self._show_idle_status()
            self.refresh(force=False)

    def _on_log(self, message: str) -> None:
        if self.watcher is None or self.busy or message.startswith(t("log.watching", where="").strip()):
            return
        text = (message.replace(" -> ", " → ").replace(t("log.moved_prefix"), "")
                .replace(t("log.trashed_prefix"), t("status.trash_arrow")))
        self._set_status(t("status.watching_event", time=time.strftime("%H:%M"), text=shorten(text, 52)), dot=True)
        if self._refresh_job is None and not self.showing_result:
            self._refresh_job = self.after(800, self._quiet_refresh)

    # ---------- pętla zdarzeń ----------

    def _poll(self) -> None:
        try:
            while True:
                event = self.events.get_nowait()
                kind = event[0]
                if kind == "progress":
                    _, done, total, name = event
                    self._set_status(f"{done}/{total}  {shorten(name, 48)}")
                elif kind == "done":
                    self._finish_cleaning(event[1])
                elif kind == "failed":
                    self._finish_cleaning(None, event[1])
                elif kind == "log":
                    self._on_log(event[1])
        except queue.Empty:
            pass
        if self.watcher is not None and not self.watcher.running:
            error = self.watcher.error
            self._stop_watcher()
            self._set_status(t("status.watch_failed", error=shorten(str(error), 50)) if error
                             else t("status.watch_ended"))
        self.after(120, self._poll)

    def close(self) -> None:
        """Zamknięcie okna: kończy bieżący plik, zatrzymuje pilnowanie i dopiero wtedy wychodzi."""
        self.stop_work.set()
        if self.worker is not None and self.worker.is_alive():
            self.worker.join(timeout=10)
        if self.watcher is not None:
            self.watcher.stop(timeout=3)
            self.watcher = None
        log.removeHandler(self._log_handler)
        self.destroy()


def run(folder: Optional[Path] = None, open_settings: bool = False) -> None:
    load_fonts()  # przed utworzeniem okna
    st.apply_theme()
    app = App(folder)
    if open_settings:
        app.after(400, app.show_settings)
    app.mainloop()
