"""Okno aplikacji: podgląd zmian, zgoda, sprzątanie i pilnowanie folderu w tle.

Zasada jak w wersji terminalowej: najpierw podgląd (niczego nie zmienia), potem pytanie
o zgodę i dopiero wtedy przenoszenie/usuwanie — dokładnie tego, co było w podglądzie.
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
from ..plan import Move, Outcome, Plan, Removal, apply_plan, make_plan
from ..watcher import BackgroundWatcher
from . import style as st
from .texts import badge, count, display_path, files, human_size, shorten
from .tk_fonts import load_fonts

IS_MAC = sys.platform == "darwin"
MOD_KEY = "Command" if IS_MAC else "Control"  # nazwa modyfikatora w tkinterze
MOD_LABEL = "⌘" if IS_MAC else "Ctrl+"
DAY_CHOICES = (7, 14, 30, 90)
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
        st.label(body, "ZANIM COKOLWIEK ZMIENIĘ", 11, st.DIM, mono_font=True).pack(anchor="w")
        heading = tk.Frame(body, bg=st.BG)
        heading.pack(anchor="w", pady=(8, 18))
        st.label(heading, title, 26, st.TEXT, bold=True).pack(side="left")
        st.label(heading, "?", 26, st.RED, bold=True).pack(side="left")

        for kind, text in lines:
            row = tk.Frame(body, bg=st.BG)
            row.pack(fill="x", pady=4)
            danger = kind == "remove"
            mark = {"move": "→", "remove": "×", "watch": "↻"}.get(kind, "·")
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
        st.ghost_button(buttons, "Anuluj", lambda: self._close(False), width=100, height=40,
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


class App(ctk.CTk):
    def __init__(self, folder: Path, days: int = 30) -> None:
        super().__init__(fg_color=st.BG)
        st.init_scaling(self)
        st.prepare_window(self)
        self.title("Sprzątacz")
        self.geometry("760x800")
        self.minsize(660, 640)
        if not getattr(sys, "frozen", False) and IS_MAC:
            # Uruchomienie ze źródeł: ikona w Docku zamiast piórka Tk (w .app robi to paczka).
            self._dock_icon = tk.PhotoImage(file=str(st.ASSETS / "icon-256.png"))
            self.iconphoto(True, self._dock_icon)

        self.root_dir = folder.expanduser().resolve()
        self.days = days if days in DAY_CHOICES else 30
        self.delete_var = tk.BooleanVar(value=True)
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
        self.bind(f"<{MOD_KEY}-o>", lambda _e: self.choose_folder())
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
        self._build_folder(body)
        self._build_installers(body)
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
        st.label(head, "NIC NIE ZNIKA BEZ TWOJEJ ZGODY", 11, st.DIM, mono_font=True).pack(side="right")

    def _build_update_bar(self) -> None:
        """Pasek „nowa wersja”: pokazywany dopiero, gdy GitHub ma nowsze wydanie."""
        self._update_host = tk.Frame(self, bg=st.BG)
        self._update_host.pack(fill="x", padx=30)
        self.update_bar = ctk.CTkFrame(self._update_host, fg_color=st.RED_SOFT, border_width=1,
                                       border_color=st.RED_LINE, corner_radius=12, bg_color=st.BG)
        self.update_text = ctk.CTkLabel(self.update_bar, text="", font=st.ctk_font(13, bold=True),
                                        text_color=st.TEXT, anchor="w")
        self.update_text.pack(side="left", padx=(16, 6), pady=8)
        ctk.CTkButton(self.update_bar, text="Później", command=self._skip_update, width=72, height=28,
                      corner_radius=14, fg_color="transparent", hover_color=st.PANEL2, text_color=st.MUTED,
                      font=st.ctk_font(12, bold=True)).pack(side="right", padx=(0, 10))
        ctk.CTkButton(self.update_bar, text="Pobierz", command=self._download_update, width=82, height=28,
                      corner_radius=14, fg_color=st.RED, hover_color=st.RED_HOVER, text_color=st.INK,
                      font=st.ctk_font(12, bold=True)).pack(side="right", padx=(0, 4))

    def _build_folder(self, parent: tk.Frame) -> None:
        section, _ = st.section_label(parent, "01", "FOLDER")
        section.pack(fill="x")
        box = st.card(parent)
        box.pack(fill="x", pady=(10, 18))
        inner = tk.Frame(box, bg=st.PANEL)
        inner.pack(fill="x", padx=18, pady=13)
        self.change_button = st.ghost_button(inner, "Zmień…", self.choose_folder, width=98, bg=st.PANEL)
        self.change_button.pack(side="right")
        texts = tk.Frame(inner, bg=st.PANEL)
        texts.pack(side="left", fill="x", expand=True)
        self.folder_label = st.label(texts, "", 14, st.TEXT, st.PANEL, mono_font=True, anchor="w")
        self.folder_label.pack(fill="x")
        st.label(texts, "Porządkuję pliki leżące luzem — podfoldery zostają nietknięte.", 12, st.DIM,
                 st.PANEL, anchor="w").pack(fill="x", pady=(4, 0))
        self._show_folder()

    def _build_installers(self, parent: tk.Frame) -> None:
        section, _ = st.section_label(parent, "02", "STARE INSTALATORY")
        section.pack(fill="x")
        box = st.card(parent)
        box.pack(fill="x", pady=(10, 18))
        inner = tk.Frame(box, bg=st.PANEL)
        inner.pack(fill="x", padx=18, pady=13)

        row = tk.Frame(inner, bg=st.PANEL)
        row.pack(fill="x")
        self.delete_switch = st.switch(row, "Usuwaj starsze niż", self.delete_var, self._on_delete_toggle,
                                       bg=st.PANEL)
        self.delete_switch.pack(side="left")
        self.days_picker = st.Segmented(row, DAY_CHOICES, self.days, self._on_days, bg=st.PANEL)
        self.days_picker.pack(side="left", padx=(14, 0))
        self.days_unit = st.label(row, "dni", 14, st.TEXT, st.PANEL, bold=True)
        self.days_unit.pack(side="left", padx=(10, 0))

        self.installers_note = st.label(inner, "", 12, st.DIM, st.PANEL, anchor="w", justify="left")
        self.installers_note.pack(fill="x", pady=(9, 0))
        self._show_installers_note()

    def _build_preview(self, parent: tk.Frame) -> None:
        section, self.preview_title = st.section_label(parent, "03", "PODGLĄD")
        section.pack(fill="x")
        self.refresh_button = st.ghost_button(section.row, "Odśwież", self.refresh, width=84, height=28,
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
        self.clean_button = st.primary_button(bar, "Posprzątaj", self.ask_clean)
        self.clean_button.pack(side="right")

        left = tk.Frame(bar, bg=st.BG)
        left.pack(side="left", fill="x", expand=True)
        self.watch_switch = st.switch(left, "Pilnuj w tle", self.watch_var, self.toggle_watch)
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
        st.label(inner, f"  ·  {MOD_LABEL}R odśwież  ·  {MOD_LABEL}O folder", 11, st.DIM,
                 st.BG2, mono_font=True).pack(side="left")
        st.label(inner, "usunięte pliki nie trafiają do kosza", 11, st.DIM, st.BG2,
                 mono_font=True).pack(side="right")

    # ---------- aktualizacje ----------

    def _check_updates(self, manual: bool = False) -> None:
        """Pyta GitHuba w tle; wynik odbiera pętla okna (tkinter nie lubi innych wątków)."""
        if manual:
            self.version_label.configure(text="sprawdzam…")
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
                    self._set_status(error or f"masz najnowszą wersję ({__version__})")
            else:
                self.after(UPDATE_EVERY_MS, self._check_updates)

        self.after(300, poll)

    def _show_update(self, release: updates.Release) -> None:
        self._update_release = release
        self.update_text.configure(text=f"Nowa wersja {release.version} jest gotowa")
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

    def _show_folder(self) -> None:
        self.folder_label.configure(text=shorten(display_path(self.root_dir), 58))

    def _show_installers_note(self) -> None:
        if self.delete_var.get():
            text = (f".dmg, .pkg, .exe, .msi… nieruszane od {self.days} dni, z folderu {INSTALLERS}. "
                    "Bez kosza — nieodwracalnie.")
        else:
            text = f"Nic nie usuwam — instalatory tylko trafiają do folderu {INSTALLERS}."
        self.installers_note.configure(text=text)

    def _show_idle_status(self) -> None:
        self.status_dot.pack_forget()
        self.status.configure(text="nowe pliki od razu trafią do folderów, dopóki okno jest otwarte")

    def _set_status(self, text: str, dot: bool = False) -> None:
        if dot:
            self.status_dot.pack(side="left", padx=(0, 7), before=self.status)
        else:
            self.status_dot.pack_forget()
        self.status.configure(text=text)

    def _set_settings_enabled(self, enabled: bool) -> None:
        state = "normal" if enabled else "disabled"
        self.change_button.configure(state=state, border_color=st.LINE2)
        self.delete_switch.configure(state=state)
        self._paint_days(enabled)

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
        max_age = self.days if self.delete_var.get() else None
        try:
            plan = make_plan(self.root_dir, max_age)
        except (FileNotFoundError, NotADirectoryError):
            self._show_problem("Nie ma takiego folderu", f"{display_path(self.root_dir)} nie istnieje. "
                               "Wybierz inny folder przyciskiem „Zmień…”.")
            return
        except PermissionError:
            hint = ("Zezwól w Ustawieniach systemowych → Prywatność i ochrona → Pliki i foldery."
                    if IS_MAC else "Sprawdź uprawnienia folderu albo wybierz inny.")
            self._show_problem("Brak dostępu do folderu", hint)
            return
        except OSError as error:
            self._show_problem("Nie udało się odczytać folderu", str(error))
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
        self.preview_title.configure(text="PODGLĄD")
        self._hide_views()
        if plan.is_empty:
            self._show_empty()
            st.set_primary_enabled(self.clean_button, False)
            return

        for category, number in plan.counts().items():
            self.chips.add(st.chip(self.chips, f"{category}/", number))
        if plan.removals:
            self.chips.add(st.chip(self.chips, "usuń", len(plan.removals), red=True))
        self.chips.pack(fill="x", pady=(12, 12))
        self.list.pack(fill="both", expand=True)

        rows = 0
        if plan.removals:
            self._group(f"DO USUNIĘCIA · {human_size(plan.removal_bytes)}", len(plan.removals), danger=True)
            for removal in plan.removals[:MAX_ROWS]:
                self._removal_row(removal)
                rows += 1
        if plan.moves:
            self._group("DO PRZENIESIENIA", len(plan.moves), top=bool(plan.removals))
            for move in plan.moves[:max(0, MAX_ROWS - rows)]:
                self._move_row(move)
                rows += 1
        hidden = len(plan.moves) + len(plan.removals) - rows
        if hidden > 0:
            st.label(self.list, f"+ {files(hidden)} więcej — wszystkie są w podsumowaniu", 11, st.DIM, st.PANEL,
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

    def _move_row(self, move: Move) -> None:
        target = f"→ {move.category}/"
        if move.renamed:
            target += f"{shorten(move.destination.name, 30)}  · nazwa zajęta"
        self._row(badge(move.source), shorten(move.source.name, NAME_LIMIT), target, move.size)

    def _removal_row(self, removal: Removal) -> None:
        where = f"z {INSTALLERS}/" if removal.path.parent.name == INSTALLERS else "leży luzem"
        age = count(removal.age_days, "dzień", "dni", "dni")
        self._row(badge(removal.path), shorten(removal.path.name, NAME_LIMIT),
                  f"× usunę · {age} bez zmian · {where}", removal.size, danger=True)

    def _show_empty(self) -> None:
        self.message.pack(fill="both", expand=True, pady=(12, 0))
        center = tk.Frame(self.message, bg=st.PANEL)
        center.place(relx=0.5, rely=0.45, anchor="center")
        st.sparkle(center, 64).pack()
        heading = tk.Frame(center, bg=st.PANEL)
        heading.pack(pady=(14, 6))
        st.label(heading, "Tu już jest porządek", 24, st.TEXT, st.PANEL, bold=True).pack(side="left")
        st.label(heading, ".", 24, st.RED, st.PANEL, bold=True).pack(side="left")
        what = "do przeniesienia ani do usunięcia" if self.delete_var.get() else "do przeniesienia"
        st.label(center, f"Nic {what} w {shorten(display_path(self.root_dir), 40)}.", 13, st.MUTED,
                 st.PANEL).pack()

    def _show_problem(self, title: str, text: str) -> None:
        self.plan = None
        self.showing_result = False
        self.preview_title.configure(text="PODGLĄD")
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
            lines.append(("move", f"Przeniosę {files(len(plan.moves))} do "
                                  f"{count(folders, 'folderu', 'folderów', 'folderów')}."))
        if plan.removals:
            installers = count(len(plan.removals), "stary instalator", "stare instalatory", "starych instalatorów")
            lines.append(("remove", f"Usunę {installers} · {human_size(plan.removal_bytes)}."))
        return lines

    def ask_clean(self) -> None:
        plan = self.plan
        if self.busy or plan is None or plan.is_empty:
            return
        note = ("Usuniętych plików nie będzie w koszu. Pozostałe pliki tylko zmienią folder."
                if plan.removals else "Pliki tylko zmienią folder — niczego nie usuwam.")
        if ConfirmDialog.ask(self, "Posprzątać teraz", self._summary_lines(plan), note, "Posprzątaj"):
            self._start_cleaning(plan)

    def _start_cleaning(self, plan: Plan) -> None:
        self.busy = True
        self.stop_work.clear()
        self._set_settings_enabled(False)
        self.refresh_button.configure(state="disabled")
        self.watch_switch.configure(state="disabled")
        self.clean_button.configure(state="disabled", text="Sprzątam…", fg_color=st.RED2)
        self._set_status("zaczynam…")

        def progress(done: int, total: int, path: Path) -> None:
            self.events.put(("progress", done, total, path.name))

        def work() -> None:
            try:
                outcome = apply_plan(plan, progress, self.stop_work)
            except Exception as error:  # nieprzewidziany błąd — okno pokaże komunikat
                self.events.put(("failed", error))
                return
            self.events.put(("done", outcome))

        self.worker = threading.Thread(target=work, name="sprzatacz-clean", daemon=True)
        self.worker.start()

    def _finish_cleaning(self, outcome: Optional[Outcome], error: Optional[BaseException] = None) -> None:
        self.busy = False
        self.worker = None
        self.clean_button.configure(text="Posprzątaj")
        self.refresh_button.configure(state="normal")
        self.watch_switch.configure(state="normal")
        self._set_settings_enabled(self.watcher is None)
        if self.watcher is not None:
            self._set_status("pilnuję w tle", dot=True)
        else:
            self._show_idle_status()
        if outcome is None:
            self._show_problem("Coś poszło nie tak", str(error))
            return
        self._show_result(outcome)

    def _show_result(self, outcome: Outcome) -> None:
        self.plan = None
        self.showing_result = True
        self.preview_title.configure(text="WYNIK")
        self._hide_views()
        st.set_primary_enabled(self.clean_button, False)
        self.message.pack(fill="both", expand=True, pady=(12, 0))
        box = tk.Frame(self.message, bg=st.PANEL)
        box.pack(fill="x", padx=26, pady=(26, 0))

        heading = tk.Frame(box, bg=st.PANEL)
        heading.pack(anchor="w")
        st.label(heading, "Gotowe", 30, st.TEXT, st.PANEL, bold=True).pack(side="left")
        st.label(heading, ".", 30, st.RED, st.PANEL, bold=True).pack(side="left")

        parts = []
        if outcome.moved:
            folders = len(outcome.counts())
            parts.append(f"Przeniesiono {files(len(outcome.moved))} do "
                         f"{count(folders, 'folderu', 'folderów', 'folderów')}.")
        if outcome.removed:
            removed = count(len(outcome.removed), "stary instalator", "stare instalatory", "starych instalatorów")
            parts.append(f"Usunięto {removed} — zwolniono {human_size(outcome.removed_bytes)}.")
        if not parts:
            parts.append("Nic nie zostało zmienione.")
        st.label(box, " ".join(parts), 14, st.MUTED, st.PANEL, wraplength=560, justify="left",
                 anchor="w").pack(fill="x", pady=(8, 16))

        chips = st.Flow(box, bg=st.PANEL)
        chips.pack(fill="x")
        for category, number in outcome.counts().items():
            chips.add(st.chip(chips, f"{category}/", number, bg=st.PANEL))
        if outcome.removed:
            chips.add(st.chip(chips, "usunięto", len(outcome.removed), red=True, bg=st.PANEL))

        if outcome.skipped or outcome.cancelled:
            path, reason = outcome.skipped[0] if outcome.skipped else (None, "")
            text = "Przerwano w trakcie. " if outcome.cancelled else ""
            if outcome.skipped:
                text += (f"Pominięto {files(len(outcome.skipped))} "
                         f"(np. {shorten(path.name, 40)} — {reason}). Zostały na miejscu.")
            st.label(box, text, 12, st.ERROR, st.PANEL, wraplength=560, justify="left",
                     anchor="w").pack(fill="x", pady=(16, 0))

        buttons = tk.Frame(box, bg=st.PANEL)
        buttons.pack(anchor="w", pady=(22, 0))
        st.ghost_button(buttons, "Otwórz folder", lambda: open_in_file_manager(self.root_dir), width=128,
                        bg=st.PANEL).pack(side="left")
        st.ghost_button(buttons, "Nowy podgląd", self.refresh, width=128, bg=st.PANEL).pack(side="left",
                                                                                           padx=(10, 0))

    # ---------- ustawienia ----------

    def choose_folder(self) -> None:
        if self.busy or self.watcher is not None:
            return
        chosen = filedialog.askdirectory(parent=self, initialdir=str(self.root_dir), mustexist=True,
                                         title="Wybierz folder do sprzątania")
        if chosen:
            self.root_dir = Path(chosen).expanduser().resolve()
            self._show_folder()
            self.refresh()

    def _on_days(self, days: int) -> None:
        self.days = days
        self._show_installers_note()
        self.refresh()

    def _on_delete_toggle(self) -> None:
        self._paint_days()
        self._show_installers_note()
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
            lines.append(("watch", "Potem każdy nowy plik od razu trafi do swojego folderu."))
            note = "Najpierw porządek z podglądu, potem pilnowanie — dopóki to okno jest otwarte."
            if plan.removals:
                note += " Stare instalatory sprawdzam co godzinę; usuwam je bez kosza."
            if not ConfirmDialog.ask(self, "Pilnować w tle", lines, note, "Włącz pilnowanie"):
                self.watch_var.set(False)
                return
        self.watcher = BackgroundWatcher(self.root_dir, self.days if self.delete_var.get() else None)
        self.watcher.start()
        self._set_settings_enabled(False)
        self._set_status("pilnuję w tle — ustawienia zmienisz po wyłączeniu", dot=True)
        self.after(1500, lambda: self.refresh(force=False))

    def _stop_watcher(self) -> None:
        watcher, self.watcher = self.watcher, None
        if watcher is not None:
            watcher.stop(timeout=3)
        self.watch_var.set(False)
        if not self.busy:
            self._set_settings_enabled(True)
            self._show_idle_status()

    def _on_log(self, message: str) -> None:
        if self.watcher is None or self.busy or message.startswith("Obserwuję"):
            return
        text = message.replace(" -> ", " → ").replace("Przeniesiono ", "")
        self._set_status(f"pilnuję · {time.strftime('%H:%M')}  {shorten(text, 52)}", dot=True)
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
            self._set_status(f"pilnowanie przerwane: {shorten(str(error), 50)}" if error else "pilnowanie zakończone")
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


def run(folder: Optional[Path] = None) -> None:
    load_fonts()  # przed utworzeniem okna
    st.apply_theme()
    app = App(folder or Path.home() / "Downloads")
    app.mainloop()
