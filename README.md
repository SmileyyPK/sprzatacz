<p align="center">
  <img src="assets/icon.svg" width="128" height="128" alt="Ikona Sprzątacza">
</p>

<h1 align="center">Sprzątacz</h1>

<p align="center">
  <b>Twój folder „Pobrane” w końcu w porządku.</b><br>
  Rozkłada pobrane pliki do podfolderów według typu, kasuje stare instalatory i może pilnować porządku w tle.
</p>

<p align="center">
  <a href="https://github.com/SmileyyPK/sprzatacz/releases/latest"><img src="https://img.shields.io/github/v/release/SmileyyPK/sprzatacz?label=wydanie&color=ff2a3d" alt="Najnowsze wydanie"></a>
  <img src="https://img.shields.io/badge/macOS-Apple%20Silicon%20%2B%20Intel-111?logo=apple" alt="macOS">
  <img src="https://img.shields.io/badge/Windows-10%20%7C%2011-0078D6?logo=windows&logoColor=white" alt="Windows 10 i 11">
  <img src="https://img.shields.io/badge/Python-3.9%2B-3776AB?logo=python&logoColor=white" alt="Python">
  <img src="https://img.shields.io/badge/watchdog-tryb%20w%20tle-4CAF50" alt="watchdog">
  <img src="https://img.shields.io/badge/internet-niepotrzebny-2ea043" alt="Działa offline">
  <a href="https://github.com/SmileyyPK/sprzatacz/actions/workflows/tests.yml"><img src="https://github.com/SmileyyPK/sprzatacz/actions/workflows/tests.yml/badge.svg" alt="Testy"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/licencja-MIT-blue" alt="Licencja MIT"></a>
</p>

<p align="center">
  <a href="https://smileyypk.github.io/"><b>smileyypk.github.io</b></a> · wszystkie moje aplikacje w jednym miejscu
</p>

---

## W skrócie

| Krok | Co się dzieje |
|:---:|---|
| **01 Folder** | Wybierasz folder do sprzątania (domyślnie **Pobrane**). |
| **02 Instalatory** | Decydujesz, po ilu dniach kasować stare instalatory (7 / 14 / 30 / 90) albo wyłączasz kasowanie. |
| **03 Podgląd** | Widzisz **dokładnie**, co gdzie trafi i co zostanie usunięte. Nic się jeszcze nie zmienia. |
| **Posprzątaj** | Po potwierdzeniu Sprzątacz wykonuje dokładnie to, co było w podglądzie. |

Nic nie znika przypadkiem: zawsze najpierw jest podgląd, a pliki o zajętej nazwie dostają `(1)`, `(2)`…
Sprzątanie działa bez internetu.

## Spis treści

- [Funkcje](#funkcje)
- [Jak wygląda porządek](#jak-wygląda-porządek)
- [Pobierz](#-pobierz)
- [Pierwsze uruchomienie](#pierwsze-uruchomienie)
- [Jak używać](#jak-używać)
- [Wiersz poleceń (dla zaawansowanych)](#wiersz-poleceń-dla-zaawansowanych)
- [Bezpieczeństwo](#bezpieczeństwo)
- [Budowanie ze źródeł](#budowanie-ze-źródeł)
- [Jak to działa (architektura)](#jak-to-działa-architektura)
- [Wydawanie nowej wersji](#wydawanie-nowej-wersji)
- [Odinstalowanie](#odinstalowanie)
- [Licencja](#licencja)

## Funkcje

| | Funkcja | Opis |
|---|---|---|
| 📂 | **Sortowanie według typu** | PDF-y, zdjęcia, instalatory, archiwa, dokumenty, wideo, muzyka i pliki Markdown lądują we własnych podfolderach. |
| ❓ | **Folder na resztę** | Pliki o nieznanym typie trafiają do `Nieznane/`, więc w „Pobranych” nic nie zostaje luzem. |
| 🗑️ | **Kasowanie starych instalatorów** | Pliki `.dmg`, `.exe`, `.pkg`… nieruszane dłużej niż 30 dni (albo tyle, ile ustawisz) są usuwane. |
| 👀 | **Tryb w tle** | Przełącznik **Pilnuj w tle** reaguje na każdy nowy plik i sprząta na bieżąco. |
| ⏳ | **Cierpliwość przy pobieraniu** | Pomija `.crdownload`, `.part` i podobne, i czeka, aż plik przestanie rosnąć. |
| 🔁 | **Bez nadpisywania** | Gdy nazwa jest zajęta, dokleja `(1)`, `(2)`… |
| 🧪 | **Najpierw podgląd** | Okno pokazuje, co zostanie przeniesione i usunięte, i pyta o zgodę. W terminalu jest `--dry-run`. |
| 🔔 | **Powiadomienie o aktualizacji** | Przy starcie sprawdza na GitHubie, czy jest nowa wersja, i pokazuje pasek z przyciskiem **Pobierz**. Kliknij numer wersji w stopce, by sprawdzić od razu. |
| 🌑 | **Czarno-czerwony wygląd** | Jak na stronie [smileyypk.github.io](https://smileyypk.github.io). |

## Jak wygląda porządek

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

Listę kategorii łatwo zmienić w [`sprzatacz/categories.py`](sprzatacz/categories.py).

## 📥 Pobierz

Gotowe wersje, bez instalowania Pythona, są w [Releases](https://github.com/SmileyyPK/sprzatacz/releases/latest)
i na stronie [smileyypk.github.io](https://smileyypk.github.io):

| System | Plik |
|---|---|
| macOS – Apple Silicon (M1 i nowsze) | [Sprzatacz-macOS-AppleSilicon.zip](https://github.com/SmileyyPK/sprzatacz/releases/latest/download/Sprzatacz-macOS-AppleSilicon.zip) |
| macOS – Intel | [Sprzatacz-macOS-Intel.zip](https://github.com/SmileyyPK/sprzatacz/releases/latest/download/Sprzatacz-macOS-Intel.zip) |
| Windows 10 i 11 | [Sprzatacz-Windows.exe](https://github.com/SmileyyPK/sprzatacz/releases/latest/download/Sprzatacz-Windows.exe) |

## Pierwsze uruchomienie

1. **Ostrzeżenie systemu.** Aplikacja nie jest podpisana płatnym certyfikatem, więc za pierwszym razem:
   na macOS **Ustawienia systemowe → Prywatność i ochrona → Otwórz mimo to**, na Windowsie
   **Więcej informacji → Uruchom mimo to**.
2. **macOS może zapytać o dostęp do folderu Pobrane.** Zgódź się, inaczej Sprzątacz nie zobaczy plików.
3. Okno od razu pokazuje **podgląd** dla folderu Pobrane. Nic się nie zmieni, dopóki nie klikniesz **Posprzątaj**.

## Jak używać

Okno ma trzy kroki:

1. **01 Folder** – domyślnie `~/Downloads`. Przycisk **Zmień…** otwiera systemowy wybór folderu.
2. **02 Stare instalatory** – usuwaj instalatory nieruszane od **7 / 14 / 30 / 90** dni albo wyłącz usuwanie
   przełącznikiem (wtedy instalatory tylko trafiają do `Instalatory/`).
3. **03 Podgląd** – liczba plików w każdym folderze i lista: co gdzie trafi, a co zostanie usunięte (na czerwono).

**Posprzątaj** pyta o potwierdzenie i wykonuje *dokładnie* to, co było w podglądzie. Pliki, które w międzyczasie
zniknęły albo się zmieniły, pomija. Na koniec pokazuje podsumowanie.

**Pilnuj w tle** (po potwierdzeniu) sprząta i obserwuje folder, dopóki okno jest otwarte. Każdy nowy plik od razu
trafia do swojego folderu.

| macOS | Windows | Akcja |
|---|---|---|
| `⌘R` | `Ctrl+R` | odśwież podgląd |
| `⌘O` | `Ctrl+O` | zmień folder |

## Wiersz poleceń (dla zaawansowanych)

```bash
python -m sprzatacz --dry-run                  # najpierw zobacz, co by się stało
python -m sprzatacz                            # jednorazowe sprzątanie ~/Downloads
python -m sprzatacz ~/Desktop/Pobrane --days 14  # inny folder, instalatory po 14 dniach
python -m sprzatacz --watch                    # działanie w tle (Ctrl+C kończy)
```

| Opcja | Domyślnie | Znaczenie |
|---|---|---|
| `folder` | `~/Downloads` | folder do sprzątania |
| `--days N` | `30` | po ilu dniach kasować instalatory |
| `--watch` | – | obserwuj folder i sprzątaj na bieżąco |
| `--dry-run` | – | tylko wypisz planowane zmiany |

Wersja do pobrania przyjmuje te same opcje (np. `Sprzatacz.app/Contents/MacOS/Sprzatacz --dry-run` na macOS
albo `Sprzatacz-Windows.exe --dry-run`), a `--terminal` uruchamia tryb w terminalu: podgląd, pytanie
„Posprzątać teraz? [t/N]” i opcjonalne pilnowanie w tle.

```
08:28:48  Obserwuję /Users/ja/Downloads (Ctrl+C aby zakończyć)
08:28:54  Przeniesiono faktura.pdf -> PDF/
08:28:54  Przeniesiono setup.dmg -> Instalatory/
```

## Bezpieczeństwo

- ⚠️ **Kasowanie instalatorów jest nieodwracalne** (pliki nie trafiają do kosza). Dlatego okno zawsze najpierw
  pokazuje podgląd, a w terminalu przy pierwszym uruchomieniu warto użyć `--dry-run`.
- 🔁 **Nic nie jest nadpisywane:** zajęta nazwa dostaje numer.
- 📁 **Tylko wybrany folder.** Sprzątacz rusza tylko pliki leżące w nim luzem (bez podfolderów).
- 🌐 **Jedno połączenie: sprawdzenie aktualizacji.** Zapytanie do `api.github.com` o najnowsze wydanie, bez
  żadnych danych o Twoich plikach. Bez internetu wszystko działa normalnie. Automatyczne sprawdzanie wyłączysz
  zmienną środowiskową `SMILEYY_NO_UPDATE_CHECK=1`.

## Budowanie ze źródeł

**Wymagania:** Python 3.9+ z Tk.

```bash
git clone https://github.com/SmileyyPK/sprzatacz.git
cd sprzatacz
python3 -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m sprzatacz.gui                              # okno
python -m unittest -v                                # testy
```

Wersja do pobrania: `pip install pyinstaller` i `python packaging/build.py`.

Testy sprawdzają sortowanie według typu, kasowanie instalatorów po zadanej liczbie dni, dopisywanie `(1)`
przy zajętej nazwie, pomijanie niedokończonych pobrań, plan (podgląd) i wykonanie dokładnie tego planu,
tryb w tle oraz teksty w oknie.

## Jak to działa (architektura)

```
sprzatacz/
├── __main__.py     // wiersz poleceń (argparse)
├── categories.py   // rozszerzenia → podfoldery
├── cleaner.py      // sortowanie i kasowanie instalatorów
├── plan.py         // podgląd (plan) i wykonanie dokładnie tego planu
├── watcher.py      // tryb w tle (watchdog)
├── updates.py      // sprawdzanie aktualizacji (GitHub Releases)
├── gui/            // okno aplikacji (customtkinter)
└── assets/         // czcionki Space Grotesk i JetBrains Mono (OFL), ikony
```

**Plan, potem wykonanie.** `plan.py` najpierw liczy listę operacji (przeniesienie albo usunięcie). Okno pokazuje
ją jako podgląd, a **Posprzątaj** wykonuje dokładnie tę listę i pomija pliki, które się w międzyczasie zmieniły.

**Przenoszenie.** `shutil.move()` działa także między dyskami. Ścieżki to obiekty `pathlib.Path`.

**Tryb w tle.** `watchdog` (`Observer` i `FileSystemEventHandler`) dostaje zdarzenie o nowym pliku. Sprzątacz
czeka, aż plik przestanie rosnąć, i dopiero wtedy go przenosi.

**Aktualizacje.** `updates.py` w osobnym wątku pobiera `releases/latest` z API GitHuba, porównuje numer wersji
z tagiem, z którego zbudowano aplikację, i wybiera plik dla Twojego systemu. Uruchomiony ze źródeł Sprzątacz
sprawdza aktualizacje tylko po kliknięciu numeru wersji.

**Okno.** Ciężka praca dzieje się w osobnym wątku, a wyniki wracają do okna (customtkinter) przez kolejkę.

## Wydawanie nowej wersji

Workflow [`release.yml`](.github/workflows/release.yml) buduje wersje na macOS (Apple Silicon i Intel)
i Windows, testuje spakowaną aplikację i publikuje pliki w Releases:

```bash
git tag v1.1.1
git push --tags
```

## Odinstalowanie

Usuń `Sprzatacz.app` z **Aplikacji** albo plik `Sprzatacz-Windows.exe`. Sprzątacz nie zostawia żadnych
ustawień ani plików poza posprzątanymi folderami.

## Licencja

[MIT](LICENSE): możesz używać, zmieniać i rozpowszechniać ten kod, jeśli zostawisz informację o autorze.

Czcionki [Space Grotesk](https://github.com/floriankarsten/space-grotesk) i
[JetBrains Mono](https://github.com/JetBrains/JetBrainsMono) są na licencji SIL Open Font License.

---

<p align="center">Zrobione przez <a href="https://smileyypk.github.io">Smileyy</a> · więcej aplikacji na <a href="https://smileyypk.github.io">smileyypk.github.io</a></p>
