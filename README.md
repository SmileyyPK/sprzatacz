<p align="center">
  <img src="assets/icon.svg" width="128" height="128" alt="Ikona Sprzątacza">
</p>

<h1 align="center">Sprzątacz</h1>

<p align="center">
  <b>Twój folder „Pobrane” w końcu w porządku.</b><br>
  Rozkłada pliki do podfolderów według typu i Twoich reguł, stare instalatory i duplikaty wyrzuca do kosza,
  a całe sprzątanie cofniesz jednym kliknięciem.
</p>

<p align="center">
  <a href="https://github.com/SmileyyPK/sprzatacz/releases/latest"><img src="https://img.shields.io/github/v/release/SmileyyPK/sprzatacz?label=wydanie&color=ff2a3d" alt="Najnowsze wydanie"></a>
  <img src="https://img.shields.io/badge/macOS-Apple%20Silicon%20%2B%20Intel-111?logo=apple" alt="macOS">
  <img src="https://img.shields.io/badge/Windows-10%20%7C%2011-0078D6?logo=windows&logoColor=white" alt="Windows 10 i 11">
  <img src="https://img.shields.io/badge/Python-3.9%2B-3776AB?logo=python&logoColor=white" alt="Python">
  <img src="https://img.shields.io/badge/watchdog-tryb%20w%20tle-4CAF50" alt="watchdog">
  <img src="https://img.shields.io/badge/send2trash-kosz-ff2a3d" alt="send2trash">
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
| **01 Foldery** | Wybierasz foldery do sprzątania: domyślnie **Pobrane**, a przyciskiem **Dodaj folder…** np. także **Pulpit**. |
| **02 Zasady** | Instalatory do kosza po 7 / 14 / 30 / 90 dniach, duplikaty do kosza, zdjęcia w `Rok/Miesiąc` i **własne reguły**. |
| **03 Podgląd** | Widzisz **dokładnie**, co gdzie trafi i co pójdzie do kosza. Nic się jeszcze nie zmienia. |
| **Posprzątaj** | Po potwierdzeniu Sprzątacz wykonuje dokładnie to, co było w podglądzie. |
| **Cofnij** | Jedno kliknięcie przenosi wszystkie pliki z powrotem i usuwa puste foldery, które powstały. |

Nic nie znika na zawsze: usuwane pliki trafiają do **kosza**, każde sprzątanie trafia do dziennika i da się je
cofnąć, a pliki o zajętej nazwie dostają `(1)`, `(2)`… Sprzątanie działa bez internetu.

## Spis treści

- [Funkcje](#funkcje)
- [Jak wygląda porządek](#jak-wygląda-porządek)
- [Pobierz](#-pobierz)
- [Pierwsze uruchomienie](#pierwsze-uruchomienie)
- [Jak używać](#jak-używać)
- [Własne reguły](#własne-reguły)
- [Cofanie sprzątania](#cofanie-sprzątania)
- [Ustawienia](#ustawienia)
- [Wiersz poleceń (dla zaawansowanych)](#wiersz-poleceń-dla-zaawansowanych)
- [Bezpieczeństwo i prywatność](#bezpieczeństwo-i-prywatność)
- [Rozwiązywanie problemów](#rozwiązywanie-problemów)
- [Budowanie ze źródeł](#budowanie-ze-źródeł)
- [Jak to działa (architektura)](#jak-to-działa-architektura)
- [Wydawanie nowej wersji](#wydawanie-nowej-wersji)
- [Odinstalowanie](#odinstalowanie)
- [Licencja](#licencja)

## Funkcje

| | Funkcja | Opis |
|---|---|---|
| 📂 | **Sortowanie według typu** | PDF-y, zdjęcia, instalatory, archiwa, dokumenty, wideo, muzyka i pliki Markdown lądują we własnych podfolderach. |
| 🗑️ | **Kosz zamiast kasowania** | Stare instalatory i duplikaty trafiają do kosza systemu (macOS i Windows). Pomyłkę odkręcisz z kosza. |
| ↩️ | **Cofnij ostatnie sprzątanie** | Dziennik zapamiętuje, skąd i dokąd trafił każdy plik. **Cofnij** (`⌘Z` / `Ctrl+Z`) odwraca całą operację. |
| 🧩 | **Własne reguły** | Np. `faktura*.pdf → Dokumenty/Faktury` albo `.stl → Druk 3D`. Reguły mają pierwszeństwo przed kategoriami. |
| 👯 | **Wykrywanie duplikatów** | Ten sam plik pobrany dwa razy (`plan.pdf` i `plan (1).pdf`) rozpoznaje po treści; kopia idzie do kosza. |
| 📅 | **Zdjęcia według daty** | Opcjonalnie `Zdjecia/2026/12/`: data z EXIF (JPEG), a gdy jej brak, data pliku. |
| 🗂️ | **Kilka folderów naraz** | Pobrane, Pulpit i dowolne inne — jeden podgląd i jedno sprzątanie dla wszystkich. |
| 👀 | **Tryb w tle** | Przełącznik **Pilnuj w tle** reaguje na każdy nowy plik we wszystkich folderach i stosuje te same zasady. |
| ⏳ | **Cierpliwość przy pobieraniu** | Pomija `.crdownload`, `.part` i podobne, i czeka, aż plik przestanie rosnąć. |
| 🧪 | **Najpierw podgląd** | Okno pokazuje, co zostanie przeniesione i co pójdzie do kosza, i pyta o zgodę. W terminalu jest `--dry-run`. |
| 🔔 | **Powiadomienie o aktualizacji** | Przy starcie sprawdza na GitHubie, czy jest nowa wersja. Kliknij numer wersji w stopce, by sprawdzić od razu. |
| 🌑 | **Czarno-czerwony wygląd** | Jak na stronie [smileyypk.github.io](https://smileyypk.github.io). |

## Jak wygląda porządek

```
Pobrane/
├── PDF/           .pdf
├── Zdjecia/       .jpg .jpeg .png .gif .webp .heic .svg …   (opcjonalnie 2026/12/…)
├── Instalatory/   .exe .msi .dmg .pkg .deb .rpm .appimage
├── Archiwa/       .zip .rar .7z .tar .gz …
├── Dokumenty/     .docx .xlsx .pptx .txt .csv …
├── Wideo/         .mp4 .mkv .mov …
├── Muzyka/        .mp3 .wav .flac …
├── MarkDown/      .md .markdown
├── Nieznane/      wszystko inne
└── …              foldery z Twoich reguł, np. Dokumenty/Faktury/ albo Druk 3D/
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
2. **macOS może zapytać o dostęp do folderu Pobrane** (i do Pulpitu, jeśli go dodasz). Zgódź się, inaczej
   Sprzątacz nie zobaczy plików.
3. Okno od razu pokazuje **podgląd** dla folderu Pobrane. Nic się nie zmieni, dopóki nie klikniesz **Posprzątaj**.

## Jak używać

1. **01 Foldery** – domyślnie `~/Downloads`. **Dodaj folder…** dokłada kolejny (np. Pulpit), `×` usuwa go z listy.
2. **02 Zasady**
   - **Instalatory do kosza po 7 / 14 / 30 / 90 dniach** – wyłączone: instalatory tylko trafiają do `Instalatory/`;
   - **Duplikaty do kosza** – drugie kopie tego samego pliku (porównuję treść, nie nazwę);
   - **Zdjęcia: Rok/Miesiąc** – zdjęcia do `Zdjecia/2026/12/` zamiast prosto do `Zdjecia/`;
   - **Własne reguły** – otwiera okno reguł (niżej).
3. **03 Podgląd** – liczba plików w każdym folderze i lista: co gdzie trafi, a co pójdzie do kosza (na czerwono).
   Przy kilku folderach każdy wiersz mówi, z którego folderu jest plik.

**Posprzątaj** pyta o potwierdzenie i wykonuje *dokładnie* to, co było w podglądzie. Pliki, które w międzyczasie
zniknęły albo się zmieniły, pomija. Na koniec pokazuje podsumowanie.

**Pilnuj w tle** (po potwierdzeniu) sprząta i obserwuje wszystkie foldery, dopóki okno jest otwarte. Każdy nowy plik
od razu trafia do swojego folderu, a jego duplikat do kosza.

| macOS | Windows | Akcja |
|---|---|---|
| `⌘R` | `Ctrl+R` | odśwież podgląd |
| `⌘O` | `Ctrl+O` | dodaj folder |
| `⌘Z` | `Ctrl+Z` | cofnij ostatnie sprzątanie |

## Własne reguły

**Własne reguły** w sekcji 02 otwierają listę reguł. Każda reguła to *wzorzec nazwy → folder*:

| Wzorzec | Pasuje do | Przykład |
|---|---|---|
| `faktura*.pdf` | `*` to dowolny ciąg znaków | `faktura*.pdf → Dokumenty/Faktury` |
| `.stl` | samo rozszerzenie | `.stl → Druk 3D` |
| `paragon` | fragment nazwy | `paragon → Dokumenty/Paragony` |

- Wielkość liter nie ma znaczenia, a reguły sprawdzam po kolei – wygrywa pierwsza pasująca.
- Reguły mają pierwszeństwo przed zwykłymi kategoriami.
- Folder liczę od sprzątanego folderu (`Pobrane/Dokumenty/Faktury`). Pełna ścieżka, np. `~/Documents/Faktury`,
  przenosi pliki poza niego.

## Cofanie sprzątania

Każde sprzątanie (przycisk, pilnowanie w tle przy włączeniu, wiersz poleceń) trafia do dziennika.
**Cofnij** (albo **Cofnij to sprzątanie** pod wynikiem) robi to, co w dzienniku, tylko od końca:

- przenosi pliki z powrotem na stare miejsce (gdy nazwa jest już zajęta, plik dostaje `(1)`);
- usuwa puste foldery, które sprzątanie utworzyło (folder z nowymi plikami zostaje);
- pomija pliki, które od tamtej pory zniknęły albo zmieniły miejsce.

Pliki z kosza wyciągniesz sam z **Kosza** (macOS) albo **Kosza** systemu Windows – system nie daje aplikacjom
wspólnego sposobu na ich przywracanie. Okno mówi, ile plików tam czeka. Dziennik pamięta ostatnie 20 sprzątań,
więc **Cofnij** można kliknąć kilka razy.

Pojedyncze pliki przenoszone przez **Pilnuj w tle** nie trafiają do dziennika – inaczej „Cofnij” cofałoby
jeden plik zamiast całego sprzątania.

## Ustawienia

Okno zapamiętuje foldery, zasady i reguły w pliku `settings.json`, a dziennik w `history.json`:

| System | Folder |
|---|---|
| macOS | `~/Library/Application Support/Sprzatacz/` |
| Windows | `%APPDATA%\Sprzatacz\` |

Tryb `--terminal` korzysta z tych samych reguł, duplikatów i zdjęć według daty co okno.

## Wiersz poleceń (dla zaawansowanych)

```bash
python -m sprzatacz --dry-run                                  # najpierw zobacz, co by się stało
python -m sprzatacz                                            # jednorazowe sprzątanie ~/Downloads
python -m sprzatacz ~/Downloads ~/Desktop --duplicates         # dwa foldery, duplikaty do kosza
python -m sprzatacz --rule "faktura*.pdf=Dokumenty/Faktury" --rule ".stl=Druk 3D"
python -m sprzatacz --photos-by-date --days 14                 # Zdjecia/Rok/Miesiąc, instalatory po 14 dniach
python -m sprzatacz --undo                                     # cofnij ostatnie sprzątanie
python -m sprzatacz --watch                                    # działanie w tle (Ctrl+C kończy)
```

| Opcja | Domyślnie | Znaczenie |
|---|---|---|
| `folder…` | `~/Downloads` | jeden albo kilka folderów do sprzątania |
| `--days N` | `30` | po ilu dniach wyrzucać instalatory do kosza |
| `--keep-installers` | – | nie wyrzucaj starych instalatorów |
| `--duplicates` | – | drugie kopie tych samych plików do kosza |
| `--photos-by-date` | – | zdjęcia do `Zdjecia/Rok/Miesiąc` |
| `--rule WZORZEC=FOLDER` | – | własna reguła (można podać kilka; działa też `→`) |
| `--undo` | – | cofnij ostatnie sprzątanie z dziennika |
| `--watch` | – | obserwuj foldery i sprzątaj na bieżąco |
| `--dry-run` | – | tylko wypisz planowane zmiany |

Wersja do pobrania przyjmuje te same opcje (np. `Sprzatacz.app/Contents/MacOS/Sprzatacz --dry-run` na macOS
albo `Sprzatacz-Windows.exe --dry-run`), a `--terminal` uruchamia tryb w terminalu: podgląd, pytanie
„Posprzątać teraz? [t/N]” i opcjonalne pilnowanie w tle.

```
08:28:48  Obserwuję /Users/ja/Downloads, /Users/ja/Desktop (Ctrl+C aby zakończyć)
08:28:54  Przeniesiono faktura_11.pdf -> Dokumenty/Faktury/
08:28:55  Do kosza: duplikat plan (1).pdf
```

## Bezpieczeństwo i prywatność

- 🗑️ **Nic nie jest kasowane na zawsze.** Instalatory i duplikaty trafiają do kosza systemu (`send2trash`).
- ↩️ **Każde sprzątanie da się cofnąć** przyciskiem **Cofnij** albo `--undo`.
- 👯 **Duplikat to identyczna treść** (rozmiar i SHA-256), nie podobna nazwa. Tuż przed wyrzuceniem porównuję
  pliki jeszcze raz; jeśli kopia się zmieniła, zostaje na miejscu.
- 🔁 **Nic nie jest nadpisywane:** zajęta nazwa dostaje numer.
- 📁 **Tylko wybrane foldery.** Sprzątacz rusza tylko pliki leżące w nich luzem (bez podfolderów).
- 🌐 **Jedno połączenie: sprawdzenie aktualizacji.** Zapytanie do `api.github.com` o najnowsze wydanie, bez
  żadnych danych o Twoich plikach. Bez internetu wszystko działa normalnie. Automatyczne sprawdzanie wyłączysz
  zmienną środowiskową `SMILEYY_NO_UPDATE_CHECK=1`.

## Rozwiązywanie problemów

| Problem | Rozwiązanie |
|---|---|
| „Brak dostępu do folderu” (macOS) | **Ustawienia systemowe → Prywatność i ochrona → Pliki i foldery** → włącz Sprzątacza dla Pobranych / Pulpitu. |
| Plik nie trafił tam, gdzie chciałem | Sprawdź kolejność reguł – wygrywa pierwsza pasująca. Potem kliknij **Cofnij**. |
| Zdjęcie trafiło do złego miesiąca | Bez daty w EXIF (np. zrzut ekranu, PNG, HEIC) liczy się data modyfikacji pliku. |
| **Cofnij** jest wyszarzone | Dziennik jest pusty albo działa **Pilnuj w tle** – wyłącz pilnowanie, żeby cofnąć. |
| Coś trafiło do kosza przez pomyłkę | Otwórz **Kosz**, kliknij plik prawym przyciskiem i wybierz **Odłóż z powrotem** (macOS) albo **Przywróć** (Windows). |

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

Wersja do pobrania: `pip install pyinstaller pillow` i `python packaging/build.py`.

Testy (z udawanym koszem, więc nie zaśmiecają prawdziwego) sprawdzają sortowanie, instalatory do kosza,
własne reguły, duplikaty, daty z EXIF, kilka folderów naraz, dziennik i cofanie, ustawienia, wiersz poleceń,
plan i wykonanie dokładnie tego planu, tryb w tle oraz teksty w oknie.

## Jak to działa (architektura)

```
sprzatacz/
├── __main__.py     // wiersz poleceń (argparse)
├── categories.py   // rozszerzenia → podfoldery
├── rules.py        // własne reguły: wzorzec → folder
├── photos.py       // data zdjęcia z EXIF → Rok/Miesiąc
├── duplicates.py   // ten sam plik dwa razy (rozmiar + SHA-256)
├── cleaner.py      // dokąd trafia plik i przenoszenie
├── plan.py         // podgląd (plan) i wykonanie dokładnie tego planu
├── trash.py        // kosz systemu (send2trash)
├── history.py      // dziennik sprzątań i cofanie
├── settings.py     // ustawienia okna (JSON)
├── watcher.py      // tryb w tle (watchdog)
├── updates.py      // sprawdzanie aktualizacji (GitHub Releases)
├── gui/            // okno aplikacji (customtkinter)
└── assets/         // czcionki Space Grotesk i JetBrains Mono (OFL), ikony
```

**Plan, potem wykonanie.** `plan.py` liczy listę operacji dla wszystkich folderów: przeniesienie (reguła, kategoria,
`Rok/Miesiąc`) albo kosz (stary instalator, duplikat). Okno pokazuje ją jako podgląd, a **Posprzątaj** wykonuje
dokładnie tę listę i pomija pliki, które się w międzyczasie zmieniły.

**Duplikaty.** Skrót SHA-256 liczę tylko dla plików o tym samym rozmiarze, więc zwykle nie czytam plików wcale.
Porównuję pliki leżące luzem między sobą i z plikami w folderze, do którego by trafiły. Zostaje najstarszy.

**Dziennik.** Po każdym sprzątaniu `history.py` zapisuje pary *skąd → dokąd*, pliki wyrzucone do kosza i nowe
foldery. Cofnięcie przechodzi listę od końca.

**Przenoszenie.** `shutil.move()` działa także między dyskami. Ścieżki to obiekty `pathlib.Path`.

**Tryb w tle.** `watchdog` (`Observer` i `FileSystemEventHandler`) dostaje zdarzenie o nowym pliku. Sprzątacz
czeka, aż plik przestanie rosnąć, liczy plan tylko dla niego i go wykonuje.

**Aktualizacje.** `updates.py` w osobnym wątku pobiera `releases/latest` z API GitHuba, porównuje numer wersji
z tagiem, z którego zbudowano aplikację, i wybiera plik dla Twojego systemu. Uruchomiony ze źródeł Sprzątacz
sprawdza aktualizacje tylko po kliknięciu numeru wersji.

**Okno.** Ciężka praca dzieje się w osobnym wątku, a wyniki wracają do okna (customtkinter) przez kolejkę.

## Wydawanie nowej wersji

Workflow [`release.yml`](.github/workflows/release.yml) buduje wersje na macOS (Apple Silicon i Intel)
i Windows, testuje spakowaną aplikację i publikuje pliki w Releases:

```bash
git tag v1.3.0
git push origin v1.3.0
```

## Odinstalowanie

Usuń `Sprzatacz.app` z **Aplikacji** albo plik `Sprzatacz-Windows.exe`, a potem folder z ustawieniami
i dziennikiem (patrz [Ustawienia](#ustawienia)).

## Licencja

[MIT](LICENSE): możesz używać, zmieniać i rozpowszechniać ten kod, jeśli zostawisz informację o autorze.

Czcionki [Space Grotesk](https://github.com/floriankarsten/space-grotesk) i
[JetBrains Mono](https://github.com/JetBrains/JetBrainsMono) są na licencji SIL Open Font License.

---

<p align="center">Zrobione przez <a href="https://smileyypk.github.io">Smileyy</a> · więcej aplikacji na <a href="https://smileyypk.github.io">smileyypk.github.io</a></p>
