# Typy zadań (pola w `EXERCISES`)

To lista typów dostępnych w silniku teraz, nie ograniczenie. Gdy zadanie wymaga innej formy, dodaje się nowy typ do silnika (nie do jednej strony).

Wspólne pola: `id`, `type`, `title`, `page` (numer strony z książki, widoczny tylko u nauczyciela), `instr`, `hint`, `kw: "SŁOWO"`, `extra: true`, `media`, `pl: "notka po polsku pod poleceniem (tylko uczeń, HTML)"`, `rule: ["klucz z RULES"]`, `plain: true`, `mode`, `interaction`. Układ: `pics`, `pre` (HTML w ramce; `<img data-img="klucz">` wstawia obrazek z `IMAGES`), `bookMedia`, `side: false`, `layout: "full" | "two"`, `cls: "nonum"`.

| type | Do czego | Najważniejsze pola |
|---|---|---|
| `match` | wyrazy do obrazków | `words`, `letters`, `key`, `cols`, `speak` |
| `photowords` | zdjęcie + wzór liter, wyraz | `items: [[img, "s _ _ pl _ _", "shoplifter"]]` |
| `gaps` | zdania z jedną luką | `items: [[przed, ["odp","wersja2"], po]]`, `bank`, `look`, `example` |
| `textgaps` | tekst / dialog z lukami `{1}` (opcjonalnie listy rozwijane) | `text`, `answers` lub `keyFrom`, `widths`, `speakers`, `lines`, `notes`, `bank`, `choices` |
| `qselect` | pytanie nad listą rozwijaną | `items`, `options`, `key` |
| `email` | e-mail z lukami | `text`, `keyFrom`, `bar` |
| `pick` | wybór jednego z dwóch lub kilku słów | `items: ["She [chased|committed] …"]`, `key` |
| `pickanswer` | [Is|Are] + odpowiedź z listy | `options`, `items`, `key`, `match` |
| `patterns` | zwrot według wzoru liter | `items: [[sytuacja, "K _ _ p …", "Keep …"]]` |
| `qa` | pytanie z rozsypanych słów + odpowiedź | `items`, `keyFrom`, `photo` |
| `choose` | luki w tekście + zdania a–c | `options`, `items`, `key` |
| `tf` | True / False | `items`, `keyFrom` |
| `open` | pytania otwarte | `items`, `keyFrom` (`KW:`), `textLink` |
| `build` | ułóż zdanie | `items: [[[słowa], ["Zdanie."]]]` |
| `order` | dialog w kolejności | `lines`, `photo` |
| `roleplay` | dialog z ukrywaniem roli | `from` (zablokowany do ułożenia `order`) albo `lines` / `free: true` (od razu dostępny) |
| `grammarcard` | karta gramatyczna bez sprawdzania | `cards: [{ title, lines: ["HTML"] }]`, `note` |
| `sounds` | dźwięki z odsłuchem (Sound Bank) | `groups: [{ sym, key, img, words }]` |
| `vocabbank` | lista słów: zdjęcie, IPA, 🔊, polski | `items: [{ en, ipa, pl, img }]`, `speak` |
| `wordsearch` | wykreślanka + tabela | `grid`, `words`, `heads`, `rows` |
| `hive` | plaster miodu, klikanie po kolei | `cells`, `path`, `marks`, `bees` |
| `puzzle` | kawałki obrazków do przeciągnięcia | `pieces`, `groups`, `clues`, `full` |
| `snake` | wąż liter | `text`, `width`, `parts` |
| `phrases` | zwroty / Glossary | `items: [["EN","PL"]]`, `speak`, `plain` |
| `flashcards` | fiszki | `decks: [{ name, cards: [{ pl, en, img, say, note }] }]`, `from` |
| `comic`, `reading`, `articles` | tekst / komiks bez numeru | `imgs` / `html`, `media` |
| `note`, `video`, `html` | notka, link do filmu, dowolny HTML | `text` / `media` / `html` |
| `writing`, `writeform`, `article` | zadania pisemne sprawdzane przez nauczyciela | `teacher: true`, `img`, `bank`, `start`, `minWords` |
| `talk` | pytania do rozmowy (przycisk losuje) | `items: [["Q?"]]` |
| `hook` | wprowadzenie do lekcji | `quote`, `author`, `img`, `credit`, `blur`, `info`, `link`, `paste`, `video`, `questions` |
| `reveal`, `timed`, `oddone`, `spotdiff`, `findfour`, `xo`, `race`, `five`, `picture` | gry (tylko u nauczyciela) | patrz demo w `test/demo.src.js` |

`PAGE.TEACHER`: `card`, `warmup`, `smalltalk`, `review`, `commands`, `roundup`, `games`, `end`, `fast`, `book`, `extra`, `keys`, `answers`, `images`, `media`, `panels`, `tips`, `transcripts`, `models`, `links`, `stages`, `leads`.
