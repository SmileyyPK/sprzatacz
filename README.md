<p align="center">
  <img src="assets/icon.svg" width="128" height="128" alt="Sprzątacz icon">
</p>

<h1 align="center">Sprzątacz</h1>

<p align="center">
  <b>Your Downloads folder, finally tidy.</b><br>
  Sorts files into subfolders by type and by your own rules, moves old installers and duplicates to the Trash,
  and undoes the whole cleanup with one click.
</p>

<p align="center">
  <a href="https://github.com/SmileyyPK/Sprzatacz/releases/latest"><img src="https://img.shields.io/github/v/release/SmileyyPK/Sprzatacz?label=release&color=ff2a3d" alt="Latest release"></a>
  <img src="https://img.shields.io/badge/macOS-Apple%20Silicon%20%2B%20Intel-111?logo=apple" alt="macOS">
  <img src="https://img.shields.io/badge/Windows-10%20%7C%2011-0078D6?logo=windows&logoColor=white" alt="Windows 10 and 11">
  <img src="https://img.shields.io/badge/Python-3.9%2B-3776AB?logo=python&logoColor=white" alt="Python">
  <img src="https://img.shields.io/badge/watchdog-background%20mode-4CAF50" alt="watchdog">
  <img src="https://img.shields.io/badge/send2trash-trash-ff2a3d" alt="send2trash">
  <img src="https://img.shields.io/badge/internet-not%20needed-2ea043" alt="Works offline">
  <a href="https://github.com/SmileyyPK/Sprzatacz/actions/workflows/tests.yml"><img src="https://github.com/SmileyyPK/Sprzatacz/actions/workflows/tests.yml/badge.svg" alt="Tests"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-blue" alt="MIT license"></a>
</p>

<p align="center">
  <a href="https://smileyypk.github.io/"><b>smileyypk.github.io</b></a> · all my apps in one place
</p>

---

## At a glance

| Step | What happens |
|:---:|---|
| **01 Folders** | Pick the folders to clean: **Downloads** by default, and with **Add folder…** e.g. your **Desktop** too. |
| **02 Rules** | Installers to the Trash after 7 / 14 / 30 / 90 days, duplicates to the Trash, photos in `Year/Month` and **custom rules**. |
| **03 Preview** | You see **exactly** where each file goes and what goes to the Trash. Nothing changes yet. |
| **Clean up** | After you confirm, Sprzątacz does exactly what the preview showed. |
| **Undo** | One click moves every file back and removes the empty folders that were created. |

Nothing is gone for good: removed files go to the **Trash**, every cleanup is logged and can be undone, and files
whose name is taken get `(1)`, `(2)`… Cleaning works without internet. The app is in English by default;
Polish is one click away in **02 Rules → Language**.

## Contents

- [✨ Features](#-features)
- [What tidy looks like](#what-tidy-looks-like)
- [Download](#-download)
- [First launch](#first-launch)
- [How to use](#how-to-use)
- [Custom rules](#custom-rules)
- [Undoing a cleanup](#undoing-a-cleanup)
- [Settings](#settings)
- [Command line (advanced)](#command-line-advanced)
- [Privacy](#privacy)
- [Troubleshooting](#troubleshooting)
- [Build from source](#build-from-source)
- [Architecture](#architecture)
- [Releasing a new version](#releasing-a-new-version)
- [Uninstall](#uninstall)
- [License](#license)

## ✨ Features

| | Feature | Description |
|---|---|---|
| 📂 | **Sort by type** | PDFs, photos, installers, archives, documents, videos, music and Markdown files land in their own subfolders. |
| 🗑️ | **Trash instead of delete** | Old installers and duplicates go to the system Trash (macOS and Windows). A mistake is fixed from the Trash. |
| ↩️ | **Undo the last cleanup** | A history log remembers where every file came from and went to. **Undo** (`⌘Z` / `Ctrl+Z`) reverses the whole operation. |
| 🧩 | **Custom rules** | E.g. `invoice*.pdf → Documents/Invoices` or `.stl → 3D Print`. Rules take priority over categories. |
| 👯 | **Duplicate detection** | The same file downloaded twice (`plan.pdf` and `plan (1).pdf`) is recognised by its content; the copy goes to the Trash. |
| 📅 | **Photos by date** | Optionally `Zdjecia/2026/12/`: the date comes from EXIF (JPEG), or from the file when EXIF has none. |
| 🗂️ | **Several folders at once** | Downloads, Desktop and any other — one preview and one cleanup for all of them. |
| 👀 | **Background mode** | The **Watch in background** switch reacts to every new file in all folders and applies the same rules. |
| ⏳ | **Patient with downloads** | Skips `.crdownload`, `.part` and similar, and waits until a file stops growing. |
| 🧪 | **Preview first** | The window shows what will be moved and what goes to the Trash, and asks for consent. The terminal has `--dry-run`. |
| 🔔 | **Update notice** | Checks GitHub for a new version at startup. Click the version number in the footer to check right away. |
| 🌐 | **English or Polish** | English by default; switch to Polski in **02 Rules → Language**. The window changes immediately and remembers the choice. |
| 🌑 | **Black-and-red look** | Same as [smileyypk.github.io](https://smileyypk.github.io). |

## What tidy looks like

```
Downloads/
├── PDF/           .pdf
├── Zdjecia/       .jpg .jpeg .png .gif .webp .heic .svg …   (optionally 2026/12/…)
├── Instalatory/   .exe .msi .dmg .pkg .deb .rpm .appimage
├── Archiwa/       .zip .rar .7z .tar .gz …
├── Dokumenty/     .docx .xlsx .pptx .txt .csv …
├── Wideo/         .mp4 .mkv .mov …
├── Muzyka/        .mp3 .wav .flac …
├── MarkDown/      .md .markdown
├── Nieznane/      everything else
└── …              folders from your rules, e.g. Documents/Invoices/ or 3D Print/
```

The folder names on disk stay as they are in every language (`Zdjecia` = Photos, `Instalatory` = Installers,
`Archiwa` = Archives, `Dokumenty` = Documents, `Wideo` = Video, `Muzyka` = Music, `Nieznane` = Other), so existing
folders keep working after switching the language. In English the preview shows both, e.g. `Photos · Zdjecia/`.
The list of categories is easy to change in [`sprzatacz/categories.py`](sprzatacz/categories.py).

## 📥 Download

Ready-made versions, no Python needed, are in [Releases](https://github.com/SmileyyPK/Sprzatacz/releases/latest)
and on [smileyypk.github.io](https://smileyypk.github.io):

| System | File |
|---|---|
| macOS – Apple Silicon (M1 and newer) | [Sprzatacz-macOS-AppleSilicon.zip](https://github.com/SmileyyPK/Sprzatacz/releases/latest/download/Sprzatacz-macOS-AppleSilicon.zip) |
| macOS – Intel | [Sprzatacz-macOS-Intel.zip](https://github.com/SmileyyPK/Sprzatacz/releases/latest/download/Sprzatacz-macOS-Intel.zip) |
| Windows 10 and 11 | [Sprzatacz-Windows.exe](https://github.com/SmileyyPK/Sprzatacz/releases/latest/download/Sprzatacz-Windows.exe) |

## First launch

1. **System warning.** The app isn't signed with a paid certificate, so the first time:
   on macOS **System Settings → Privacy & Security → Open Anyway**, on Windows
   **More info → Run anyway**.
2. **macOS may ask for access to the Downloads folder** (and to the Desktop, if you add it). Allow it, otherwise
   Sprzątacz can't see the files.
3. The window immediately shows a **preview** for the Downloads folder. Nothing changes until you click **Clean up**.

## How to use

1. **01 Folders** – `~/Downloads` by default. **Add folder…** adds another one (e.g. Desktop), `×` removes it from the list.
2. **02 Rules**
   - **Installers to Trash after 7 / 14 / 30 / 90 days** – when off, installers are only moved to `Instalatory/`;
   - **Duplicates to Trash** – second copies of the same file (content is compared, not names);
   - **Photos: Year/Month** – photos go to `Zdjecia/2026/12/` instead of straight to `Zdjecia/`;
   - **Custom rules…** – opens the rules window (below);
   - **Language** – English / Polski.
3. **03 Preview** – the number of files for each folder and a list: where each file goes and what goes to the Trash
   (in red). With several folders, every row says which folder the file is from.

**Clean up** asks for confirmation and does *exactly* what the preview showed. Files that disappeared or changed in
the meantime are skipped. At the end you get a summary.

**Watch in background** (after confirming) cleans up and then watches all folders while the window is open. Every new
file goes straight into its folder, and its duplicate to the Trash.

| macOS | Windows | Action |
|---|---|---|
| `⌘R` | `Ctrl+R` | refresh the preview |
| `⌘O` | `Ctrl+O` | add a folder |
| `⌘Z` | `Ctrl+Z` | undo the last cleanup |

## Custom rules

**Custom rules…** in section 02 opens the list of rules. Each rule is a *name pattern → folder*:

| Pattern | Matches | Example |
|---|---|---|
| `invoice*.pdf` | `*` means any characters | `invoice*.pdf → Documents/Invoices` |
| `.stl` | just the extension | `.stl → 3D Print` |
| `receipt` | part of the name | `receipt → Documents/Receipts` |

- Letter case doesn't matter, and rules are checked in order – the first match wins.
- Rules take priority over the usual categories.
- The folder is relative to the cleaned folder (`Downloads/Documents/Invoices`). A full path, e.g.
  `~/Documents/Invoices`, moves files outside of it.

## Undoing a cleanup

Every cleanup (the button, turning on background watching, the command line) is written to a history log.
**Undo** (or **Undo this cleanup** below the result) replays the log backwards:

- moves files back to where they were (if the name is taken by then, the file gets `(1)`);
- removes empty folders the cleanup created (a folder with new files stays);
- skips files that have disappeared or moved since.

Files in the Trash are restored by you from the **Trash** (macOS) or the Windows **Recycle Bin** – the systems don't
offer apps a common way to restore them. The window tells you how many are waiting there. The log keeps the last
20 cleanups, so **Undo** can be clicked several times.

Single files moved by **Watch in background** aren't logged – otherwise "Undo" would revert one file instead of the
whole cleanup.

## Settings

The window remembers folders, rules, custom rules and the language in `settings.json`, and the history log in
`history.json`:

| System | Folder |
|---|---|
| macOS | `~/Library/Application Support/Sprzatacz/` |
| Windows | `%APPDATA%\Sprzatacz\` |

- **Language:** English (default) or Polski, in **02 Rules → Language**. It's applied right away and saved as
  `"language": "en"` / `"pl"`. Settings from older versions without this key start in English.
- The `--terminal` mode and the command line use the same language; `--terminal` also uses the same custom rules,
  duplicates and photos-by-date options as the window.

**Started from [SmileyyHub](https://github.com/SmileyyPK/SmileyyHub).** The hub passes `--language en|pl`
(saved like the **Language** switch) and, for **Open full settings**, `--settings`: the window opens and the
**02 Rules** card flashes red. `--settings` always opens the window, never a cleanup.

## Command line (advanced)

```bash
python -m sprzatacz --dry-run                                  # first see what would happen
python -m sprzatacz                                            # one-off cleanup of ~/Downloads
python -m sprzatacz ~/Downloads ~/Desktop --duplicates         # two folders, duplicates to the Trash
python -m sprzatacz --rule "invoice*.pdf=Documents/Invoices" --rule ".stl=3D Print"
python -m sprzatacz --photos-by-date --days 14                 # Zdjecia/Year/Month, installers after 14 days
python -m sprzatacz --undo                                     # undo the last cleanup
python -m sprzatacz --watch                                    # run in the background (Ctrl+C stops)
```

| Option | Default | Meaning |
|---|---|---|
| `folder…` | `~/Downloads` | one or more folders to clean |
| `--days N` | `30` | after how many days installers go to the Trash |
| `--keep-installers` | – | don't remove old installers |
| `--duplicates` | – | second copies of the same files to the Trash |
| `--photos-by-date` | – | photos into `Zdjecia/Year/Month` |
| `--rule PATTERN=FOLDER` | – | a custom rule (can be repeated; `→` works too) |
| `--undo` | – | undo the last cleanup from the log |
| `--watch` | – | watch the folders and clean up as files arrive |
| `--dry-run` | – | only print the planned changes |

The downloaded version takes the same options (e.g. `Sprzatacz.app/Contents/MacOS/Sprzatacz --dry-run` on macOS
or `Sprzatacz-Windows.exe --dry-run`), and `--terminal` starts the terminal mode: a preview, the question
"Clean up now? [y/N]" and optional background watching.

```
08:28:48  Watching /Users/me/Downloads, /Users/me/Desktop (Ctrl+C to stop)
08:28:54  Moved invoice_11.pdf -> Documents/Invoices/
08:28:55  To Trash: duplicate plan (1).pdf
```

## Privacy

- 🗑️ **Nothing is deleted for good.** Installers and duplicates go to the system Trash (`send2trash`).
- ↩️ **Every cleanup can be undone** with the **Undo** button or `--undo`.
- 👯 **A duplicate means identical content** (size and SHA-256), not a similar name. Right before trashing, the files
  are compared again; if the copy has changed, it stays where it is.
- 🔁 **Nothing is overwritten:** a taken name gets a number.
- 📁 **Only the chosen folders.** Sprzątacz only touches files lying loose in them (not in subfolders).
- 🌐 **One connection: the update check.** A request to `api.github.com` for the latest release, with no data about
  your files. Without internet everything works normally. Turn off the automatic check with the environment variable
  `SMILEYY_NO_UPDATE_CHECK=1`.

## Troubleshooting

| Problem | Solution |
|---|---|
| "No access to the folder" (macOS) | **System Settings → Privacy & Security → Files and Folders** → enable Sprzątacz for Downloads / Desktop. |
| A file didn't go where I wanted | Check the order of the rules – the first match wins. Then click **Undo**. |
| A photo went to the wrong month | Without an EXIF date (e.g. a screenshot, PNG, HEIC) the file's modification date counts. |
| **Undo** is greyed out | The log is empty or **Watch in background** is on – turn watching off to undo. |
| Something went to the Trash by mistake | Open the **Trash**, right-click the file and choose **Put Back** (macOS) or **Restore** (Windows). |
| I want the app in Polish | **02 Rules → Language → Polski**. |

## Build from source

**Requirements:** Python 3.9+ with Tk.

```bash
git clone https://github.com/SmileyyPK/Sprzatacz.git
cd Sprzatacz
python3 -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m sprzatacz.gui                              # the window
python -m unittest -v                                # tests
```

Downloadable version: `pip install pyinstaller pillow` and `python packaging/build.py`.

The tests (with a fake Trash, so the real one stays clean) cover sorting, installers to the Trash, custom rules,
duplicates, EXIF dates, several folders at once, the history log and undo, settings, the command line, the plan and
running exactly that plan, background mode, the window texts and the translations (English default, Polish switch,
saved language, no missing keys, matching placeholders).

## Architecture

```
sprzatacz/
├── __main__.py     // command line (argparse)
├── i18n.py         // all texts in English and Polish, t() / tn() and the current language
├── categories.py   // extensions → subfolders
├── rules.py        // custom rules: pattern → folder
├── photos.py       // photo date from EXIF → Year/Month
├── duplicates.py   // the same file twice (size + SHA-256)
├── cleaner.py      // where a file goes, and moving it
├── plan.py         // the preview (plan) and running exactly that plan
├── trash.py        // system Trash (send2trash)
├── history.py      // cleanup history and undo
├── settings.py     // window settings (JSON), including the language
├── watcher.py      // background mode (watchdog)
├── updates.py      // update check (GitHub Releases)
├── gui/            // the app window (customtkinter)
└── assets/         // Space Grotesk and JetBrains Mono fonts (OFL), icons
```

**Plan, then run.** `plan.py` computes the list of operations for all folders: a move (rule, category,
`Year/Month`) or the Trash (old installer, duplicate). The window shows it as a preview, and **Clean up** runs
exactly that list, skipping files that changed in the meantime.

**Duplicates.** The SHA-256 hash is only computed for files of the same size, so usually no file is read at all.
Loose files are compared with each other and with the files in the folder they would go to. The oldest one stays.

**History.** After every cleanup `history.py` saves *from → to* pairs, the files moved to the Trash and the new
folders. Undo walks the list backwards.

**Moving.** `shutil.move()` works across drives too. Paths are `pathlib.Path` objects.

**Background mode.** `watchdog` (`Observer` and `FileSystemEventHandler`) gets an event about a new file. Sprzątacz
waits until the file stops growing, computes a plan just for it and runs it.

**Updates.** `updates.py` fetches `releases/latest` from the GitHub API in a separate thread, compares the version
number with the tag the app was built from and picks the file for your system. When run from source, Sprzątacz
only checks for updates after you click the version number.

**Languages.** Every user-visible text lives in `i18n.py` (`STRINGS["en"]` and `STRINGS["pl"]`, with plural forms:
two in English, three in Polish). Switching the language rebuilds the window on the spot.

**Window.** Heavy work happens in a separate thread, and results come back to the window (customtkinter) through a queue.

## Releasing a new version

The [`release.yml`](.github/workflows/release.yml) workflow builds the macOS (Apple Silicon and Intel) and Windows
versions, tests the packaged app and publishes the files in Releases:

```bash
git tag v1.4.0
git push origin v1.4.0
```

## Uninstall

Delete `Sprzatacz.app` from **Applications** or the `Sprzatacz-Windows.exe` file, then the folder with the settings
and history (see [Settings](#settings)).

## License

[MIT](LICENSE): you can use, change and share this code as long as you keep the author notice.

The [Space Grotesk](https://github.com/floriankarsten/space-grotesk) and
[JetBrains Mono](https://github.com/JetBrains/JetBrainsMono) fonts are under the SIL Open Font License.

---

<p align="center">Made by <a href="https://smileyypk.github.io">Smileyy</a> · more apps at <a href="https://smileyypk.github.io">smileyypk.github.io</a></p>
