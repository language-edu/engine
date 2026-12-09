# engine

Wspólny silnik interaktywnych stron z zadaniami domowymi (language-edu).

- `v1/engine.js`, `v1/engine.css` – silnik. Każda strona zawiera tylko swoją treść (`window.PAGE`) i wczytuje silnik z `https://language-edu.github.io/engine/v1/`.
- `tools/build.py` – z jednego pliku źródłowego `<slug>.src.js` buduje `<slug>.html` (uczeń) i `<slug>-teacher.html` (nauczyciel).
- `tools/encrypt.sh` – szyfruje strony (StatiCrypt) i wypisuje linki z hasłem. Wersja nauczycielska ma osobne „Zapamiętaj mnie”.
- `test/` – strona testowa ze wszystkimi głównymi typami zadań. Sprawdzać ją po każdej zmianie silnika, w obu wersjach, na komputerze i telefonie.

Zmiana w `v1/` działa od razu na wszystkich stronach (po ok. 10 minutach, cache GitHub Pages). Zmiany niezgodne wstecz idą do nowego katalogu `v2/`.

## Etykiety lekcji

W źródle strony: `unit` (np. `8`) i `lesson`. Lekcja może mieć numer (`3`) albo literę (`A`, `B`), a lekcje specjalne własny skrót (np. `PE`, `RC`). Ten sam zapis jest w kolumnie `Lekcja` zakładki „Materiały”: `8` = cały unit, `8.B` = lekcja B, `8.RC` = lekcja specjalna `RC`. Poprzednia lekcja (dla fiszek round-up) to ta sama litera lub numer minus jeden w obrębie unitu. Lekcje specjalne (litery inne niż A–D) nie mają poprzedniej.

## Narzędzia

| Narzędzie | Do czego |
|---|---|
| `tools/build.py` | z `<slug>.src.js` buduje `<slug>.html` (uczeń) i `<slug>-teacher.html` (nauczyciel) |
| `tools/test.py` | test regresji w Playwright (Chromium); uruchamiany automatycznie przy każdej zmianie silnika (GitHub Actions) |
| `tools/encrypt.sh` | szyfrowanie StatiCrypt, osobny klucz „Zapamiętaj mnie” dla nauczyciela |
| `tools/publish.py` | jedna komenda: test, build, szyfrowanie, kontrola wyniku, linki |

### publish.py

```
python3 tools/publish.py series.json lessons/<slug>.src.js --out out
```

Konfiguracja serii (`series.json`) zawiera adres repozytorium, sól, adres bazy i listę zakazanych słów, ale **nigdy haseł**. Hasła i token bazy podaje się wyłącznie zmiennymi środowiskowymi `PUBLISH_STUDENT_PASS`, `PUBLISH_TEACHER_PASS` i `PUBLISH_DB_TOKEN` (lokalnie w terminalu, w GitHub Actions jako Secrets).

Skrypt odmawia zapisu, jeśli w wyniku jest coś niezaszyfrowanego (np. `data-ans`, `PAGE.EXERCISES`) albo któreś zakazane słowo (nazwa serii, wydawnictwa) w nazwie pliku, slugu lub treści. Do `out` trafiają tylko zaszyfrowane strony. Linki z hasłami zapisuje do `out.links.tsv` poza katalogiem wyjściowym, żeby przypadkiem nie trafiły do repozytorium. Niczego nie wgrywa na GitHub.

## Typy zadań

Wspólne pola: `id`, `type`, `title`, `page`, `instr`, `hint`, `kw`, `extra`, `media`, `rule`, `plain`, `mode`, `interaction`, `pics`, `pre`, `layout`, `cls`. Pełna lista typów (`match`, `gaps`, `textgaps`, `qselect`, `pick`, `pickanswer`, `qa`, `tf`, `open`, `build`, `order`, `roleplay`, `hive`, `puzzle`, `phrases`, `flashcards`, `writing`, `talk`, `hook`, gry `reveal`, `timed`, `oddone`, `spotdiff`, `findfour`, `xo`, `race`, `five`, `picture` i inne) jest opisana w `docs/exercise-types.md`.

Zasady: słowa-klucze wpisuje się jawnie (`kw: "SOFA"`), numery stron są tylko u nauczyciela, a odpowiedzi wyświetlane dokładnie jak w kluczu (pierwsza wersja przed `|`).
