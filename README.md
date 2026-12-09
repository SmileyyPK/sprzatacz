<div align="center">

# 🧹 Sprzątacz

**Twój folder „Pobrane” w końcu w porządku.**

Skrypt w Pythonie, który sam rozkłada pobrane pliki do podfolderów według typu,
kasuje stare instalatory i — jeśli chcesz — pilnuje porządku w tle.

![Python](https://img.shields.io/badge/Python-3.9+-3776AB?logo=python&logoColor=white)
![watchdog](https://img.shields.io/badge/watchdog-tryb_w_tle-4CAF50)
![Platformy](https://img.shields.io/badge/macOS%20%7C%20Windows%20%7C%20Linux-lightgrey)

</div>

---

## ✨ Co potrafi

| | Funkcja | Opis |
|---|---|---|
| 📂 | **Sortowanie według typu** | PDF-y, zdjęcia, instalatory, archiwa, dokumenty, wideo, muzyka i pliki Markdown lądują we własnych podfolderach. |
| ❓ | **Folder na resztę** | Pliki o nieznanym typie trafiają do `Nieznane/` — w „Pobranych” nie zostaje nic luzem. |
| 🗑️ | **Kasowanie starych instalatorów** | Pliki `.dmg`, `.exe`, `.pkg`… starsze niż 30 dni (lub tyle, ile ustawisz) są usuwane. |
| 👀 | **Tryb w tle** | Z biblioteką `watchdog` reaguje na każdy nowy plik i sprząta na bieżąco. |
| ⏳ | **Cierpliwość przy pobieraniu** | Pomija `.crdownload`, `.part` itp. i czeka, aż plik przestanie rosnąć. |
| 🔁 | **Bez nadpisywania** | Gdy nazwa jest zajęta, dokleja `(1)`, `(2)`… — nic nie ginie. |
| 🧪 | **Tryb próbny** | `--dry-run` pokazuje, co by się stało, niczego nie ruszając. |

## 🗂️ Jak wygląda porządek

```
Pobrane/
├── PDF/           .pdf
├── Zdjecia/       .jpg .jpeg .png .gif .webp .heic .svg …
├── Instalatory/   .exe .msi .dmg .pkg .deb .rpm .appimage
├── Archiwa/       .zip .rar .7z .tar .gz …
├── Dokumenty/     .docx .xlsx .pptx .txt .csv …
├── Wideo/         .mp4 .mkv .mov …
├── Muzyka/        .mp3 .wav .flac …
├── MarkDown/      .md .markdown
└── Nieznane/      wszystko inne
```

Pliki o nieznanym rozszerzeniu (albo bez rozszerzenia) trafiają do `Nieznane/`. Listę kategorii łatwo zmienić w
[`sprzatacz/categories.py`](sprzatacz/categories.py).

## 📥 Pobierz

Gotowe wersje, bez instalowania Pythona ani Xcode, są w [Releases](https://github.com/SmileyyPK/sprzatacz/releases/latest) i na stronie [smileyypk.github.io](https://smileyypk.github.io):

| System | Plik |
|---|---|
| macOS – Apple Silicon (M1 i nowsze) | [Sprzatacz-macOS-AppleSilicon.zip](https://github.com/SmileyyPK/sprzatacz/releases/latest/download/Sprzatacz-macOS-AppleSilicon.zip) |
| macOS – Intel | [Sprzatacz-macOS-Intel.zip](https://github.com/SmileyyPK/sprzatacz/releases/latest/download/Sprzatacz-macOS-Intel.zip) |
| Windows 10/11 | [Sprzatacz-Windows.exe](https://github.com/SmileyyPK/sprzatacz/releases/latest/download/Sprzatacz-Windows.exe) |

Aplikacje nie są podpisane płatnym certyfikatem Apple ani Microsoft, więc przy pierwszym uruchomieniu system zapyta o zgodę: na macOS **Ustawienia systemowe → Prywatność i ochrona → Otwórz mimo to**, na Windows **Więcej informacji → Uruchom mimo to**. Po dwukliku program najpierw pokazuje podgląd zmian i pyta o zgodę, zanim cokolwiek przeniesie lub usunie.

## 🚀 Szybki start

```bash
git clone https://github.com/SmileyyPK/sprzatacz.git
cd sprzatacz
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

## 🛠️ Użycie

```bash
# Najpierw zobacz, co by się stało
python -m sprzatacz --dry-run

# Jednorazowe sprzątanie ~/Downloads
python -m sprzatacz

# Inny folder i instalatory kasowane po 14 dniach
python -m sprzatacz ~/Desktop/Pobrane --days 14

# Działanie w tle (Ctrl+C kończy)
python -m sprzatacz --watch
```

| Opcja | Domyślnie | Znaczenie |
|---|---|---|
| `folder` | `~/Downloads` | folder do sprzątania |
| `--days N` | `30` | po ilu dniach kasować instalatory |
| `--watch` | — | obserwuj folder i sprzątaj na bieżąco |
| `--dry-run` | — | tylko wypisz planowane zmiany |

Przykładowy wynik:

```
08:28:48  Obserwuję /Users/ja/Downloads (Ctrl+C aby zakończyć)
08:28:54  Przeniesiono faktura.pdf -> PDF/
08:28:54  Przeniesiono setup.dmg -> Instalatory/
08:28:54  Przeniesiono zdjecia.zip -> Archiwa/
```

## 🧠 Czego się tu nauczysz

- **`pathlib`** — ścieżki jako obiekty: `Path.home()`, `iterdir()`, `suffix`, `stem`, `with_name()`, operator `/`.
- **`shutil`** — `shutil.move()` przenosi pliki, także między dyskami.
- **`watchdog`** — `Observer` i `FileSystemEventHandler` reagują na zdarzenia systemu plików.
- **`argparse`, `logging`, `threading`** — wygodny interfejs, czytelne komunikaty i równoległa obsługa plików.

## 📁 Struktura projektu

```
sprzatacz/
├── __main__.py     # interfejs wiersza poleceń
├── categories.py   # rozszerzenia → podfoldery
├── cleaner.py      # sortowanie i kasowanie instalatorów
└── watcher.py      # tryb w tle (watchdog)
tests/
└── test_cleaner.py
```

## 🧪 Testy

```bash
python -m unittest -v
```

## ⚠️ Uwaga

Kasowanie instalatorów jest **nieodwracalne** (pliki nie trafiają do kosza).
Przy pierwszym uruchomieniu użyj `--dry-run`.

## 📄 Licencja

MIT – możesz używać, zmieniać i rozpowszechniać ten kod, jeśli zostawisz informację o autorze. Pełna treść jest w pliku [LICENSE](LICENSE).
