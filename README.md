<div align="center">

# 🧹 Sprzątacz

**Twój folder „Pobrane” w końcu w porządku.**

Aplikacja w Pythonie, która sama rozkłada pobrane pliki do podfolderów według typu,
kasuje stare instalatory i — jeśli chcesz — pilnuje porządku w tle.
Ma okno (podgląd → zgoda → porządek), a dla zaawansowanych zostaje wersja w terminalu.

![Python](https://img.shields.io/badge/Python-3.9+-3776AB?logo=python&logoColor=white)
![watchdog](https://img.shields.io/badge/watchdog-tryb_w_tle-4CAF50)
![customtkinter](https://img.shields.io/badge/customtkinter-okno-ff2a3d)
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
| 🧪 | **Najpierw podgląd** | Okno pokazuje, co zostanie przeniesione i usunięte, i pyta o zgodę; w terminalu `--dry-run`. |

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

Aplikacje nie są podpisane płatnym certyfikatem Apple ani Microsoft, więc przy pierwszym uruchomieniu system zapyta o zgodę: na macOS **Ustawienia systemowe → Prywatność i ochrona → Otwórz mimo to**, na Windows **Więcej informacji → Uruchom mimo to**. Po dwukliku otwiera się okno aplikacji — najpierw pokazuje podgląd zmian i pyta o zgodę, zanim cokolwiek przeniesie lub usunie.

## 🚀 Szybki start

```bash
git clone https://github.com/SmileyyPK/sprzatacz.git
cd sprzatacz
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

## 🪟 Okno aplikacji

Po uruchomieniu (dwuklik albo `python -m sprzatacz.gui [folder]` ze źródeł) okno ma trzy kroki:

1. **01 Folder** — domyślnie `~/Downloads`, przycisk **Zmień…** otwiera systemowy wybór folderu.
2. **02 Stare instalatory** — usuwaj instalatory nieruszane od **7 / 14 / 30 / 90** dni albo wyłącz usuwanie przełącznikiem (wtedy instalatory tylko trafiają do `Instalatory/`).
3. **03 Podgląd** — liczba plików w każdym folderze i lista: co gdzie trafi, a co zostanie usunięte (na czerwono). Nic się jeszcze nie zmienia.

**Posprzątaj** pyta o potwierdzenie i wykonuje *dokładnie* to, co było w podglądzie — pliki, które w międzyczasie zniknęły albo się zmieniły, pomija. Na koniec pokazuje podsumowanie.
Przełącznik **Pilnuj w tle** (po potwierdzeniu) sprząta i obserwuje folder, dopóki okno jest otwarte — każdy nowy plik od razu trafia do swojego folderu.
Skróty: `⌘R`/`Ctrl+R` odśwież podgląd, `⌘O`/`Ctrl+O` zmień folder.

## 🛠️ Wiersz poleceń (dla zaawansowanych)

Ze źródeł:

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

Wersja do pobrania przyjmuje te same opcje (np. `Sprzatacz.app/Contents/MacOS/Sprzatacz --dry-run`
na macOS albo `Sprzatacz.exe --dry-run` na Windows), a `--terminal` uruchamia dawny tryb w terminalu:
podgląd, pytanie „Posprzątać teraz? [t/N]” i opcjonalne pilnowanie w tle.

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
- **`customtkinter`** — okno aplikacji; ciężka praca w osobnym wątku, a wyniki wracają do okna przez kolejkę.

## 📁 Struktura projektu

```
sprzatacz/
├── __main__.py     # interfejs wiersza poleceń
├── categories.py   # rozszerzenia → podfoldery
├── cleaner.py      # sortowanie i kasowanie instalatorów
├── plan.py         # podgląd (plan) i wykonanie dokładnie tego planu
├── watcher.py      # tryb w tle (watchdog)
├── gui/            # okno aplikacji (customtkinter)
└── assets/         # czcionki Space Grotesk i JetBrains Mono (OFL), ikony
tests/
├── test_cleaner.py
├── test_plan.py
├── test_texts.py
└── test_watcher.py
```

## 🧪 Testy

```bash
python -m unittest -v
```

## ⚠️ Uwaga

Kasowanie instalatorów jest **nieodwracalne** (pliki nie trafiają do kosza).
Okno zawsze najpierw pokazuje podgląd; w terminalu przy pierwszym uruchomieniu użyj `--dry-run`.

## 📄 Licencja

MIT – możesz używać, zmieniać i rozpowszechniać ten kod, jeśli zostawisz informację o autorze. Pełna treść jest w pliku [LICENSE](LICENSE).
