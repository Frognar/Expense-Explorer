# Raport audytu dokumentacji: setup

Data: 2026-12-05. Źródła: audyty `factory-docs` dla zakresów `.`, `src`, `tests`, `ocr` oraz problemy
strukturalne wykryte przez `fx docs audit-plan` (60).

## Podsumowanie

- Jedynym dokumentem Markdown w repozytorium jest główny `README.md`; nie spełnia konwencji (brak
  `# <tytuł>` i pięciu wymaganych sekcji) i jest w kilku miejscach niezgodny z kodem.
- Brakuje README w 59 katalogach (`ocr`, całe `src`, całe `tests`).
- Wyłączone z README (konfiguracja): `src/ExpenseExplorer.Infrastructure/Persistence/Migrations`,
  `src/ExpenseExplorer.Web/wwwroot`, `res/imgs`, `*/Properties`, `.aspire` (oraz automatycznie `.claude`,
  `.github`, `docs/factory`).

## Czego brakuje

| Zakres | Brakujące README |
|---|---|
| `ocr` | `ocr/` |
| `tests` | `tests/`, `tests/ExpenseExplorer.Api.Tests/`, `tests/ExpenseExplorer.Api.Tests/Import/`, `tests/ExpenseExplorer.Domain.Tests/` |
| `src` | `src/`, `src/aspire/`, `src/aspire/AppHost/`, projekty `Api`, `Application`, `Contracts`, `Domain`, `Infrastructure`, `Web` i wszystkie ich podkatalogi (łącznie 54) |
| `.` | ewentualnie `res/` — pytanie poniżej |

## Co jest nieprawdziwe (główny README.md)

1. CLI `users`: podane role `reader|editor`; kod ma też `admin` (`UserCommandLine.cs:18,20`, `UserRole.cs:13`).
2. „A reader can browse everything” — budżet (także odczyt) tylko dla editora/admina (`Routing.cs:27-28`),
   logi tylko dla admina (`Routing.cs:30-31`).
3. „Sign-in with read-only and full access roles” — są trzy role.
4. Odhaczone jako niezrobione, a zrobione: zarządzanie paragonami, pozycjami, przeglądanie paragonów,
   przeglądanie sklepów/pozycji/kategorii (słowniki).
5. Raporty: brak raportu miesięcznego i raportów okresów budżetu.
6. Import: brak importu e-maila Allegro.
7. Lista funkcji: brak budżetu, panelu logów, języków PL/EN, ciemnego motywu.
8. „Project layout”: brak `Application`, `Contracts`, `Infrastructure`; AppHost uruchamia też OCR.
9. Notka „The application is being rewritten as a Web API…” — prawdopodobnie nieaktualna (pytanie).

## Rozbieżność kodu (nie dokumentacji) — do decyzji

`ExpenseExplorerDbContext` deklaruje ograniczenia CHECK `ck_budget_funds_day`, `ck_budget_items_day`,
`ck_budget_items_amount_not_negative`, a migracja `RemoveBudgetDayAndEstimate` usunęła kolumny `day` i
`estimate`; w PostgreSQL ograniczenia zniknęły razem z kolumnami, więc baza nie pilnuje `amount >= 0` w
`budget_items`. Audyt dokumentacji nie zmienia kodu.

## Co się zmieni

- `README.md` (root): struktura `# Expense-Explorer` + Purpose / Contents / Public API / Dependencies and
  flows / Decisions, invariants, pitfalls; dotychczasowe sekcje (logo, Note, Deployment, Accounts,
  Features, Contributing, License) przeniesione za wymagane i poprawione zgodnie z punktami powyżej.
- Nowe README we wszystkich 59 katalogach, każde z pięcioma sekcjami i linkiem do rodzica; treść według
  planów audytów (warstwy Domain ← Application (+Contracts) ← Infrastructure ← Api (+Web), reguły
  domeny, porty, persystencja, endpointy i polityki, importy, frontend, testy, usługa OCR).
- Uzasadnienia decyzji, na które nie ma odpowiedzi: `Not documented.`

## Decyzje z odpowiedzi (szczegóły: `answers.md`)

- Root: notka o rewrite → „rewrite zakończony, poprzednia wersja na gałęzi `main-2609-archive`” (Q-01);
  liczba „300 MB” usunięta (Q-02); port 5432 i dane logowania w compose — świadome, sieć domowa (Q-03);
  ścisła analiza — jakość kodu (Q-04); postgres:16 — dane na Pi, konieczność migracji niesprawdzona
  (Q-05); Features jako lista gotowych funkcji, sekcja Contributing usunięta (Q-06); `res/` bez README —
  `docs.exclude` zmienione z `res/imgs` na `res` (Q-07).
- ocr: http.server i RapidOCR dobrane przez Claude, kryterium: działało na skanowanych paragonach;
  obecnie dobrze rozpoznawane są tylko paragony z Dino (Q-08, Q-11); limit 20 MB w OCR i API musi być
  równy (Q-09); logowanie żądań — Not documented (Q-10); `score` zostaje w kontrakcie (Q-12).
- tests: układ projektów i data testowa — Not documented (Q-13, Q-14); postgres w testach zmieniany razem
  z produkcyjnym (Q-15); MTP — nowy standard .NET 10 (Q-16); pliki importu mogą być syntetyczne lub
  prawdziwe zanonimizowane (Q-17).
- src: CHECK-i budżetu — pułapka + backlog (Q-20); parsery importu powinny wyjść z Api (Api to tylko
  warstwa wejściowa) — dług + backlog (Q-19); budżet tylko dla editora — pierwotnie dane wrażliwe,
  właściciel rozważa rezygnację z logowania (Q-22, Q-29); statyczne use case'y — Not documented (Q-23);
  Application → Contracts to reguła CQRS-lite (Q-24); brak agregatu budżetu — dług + backlog (Q-25);
  kwoty w PLN, zakupy w obcej walucie wpisywane po kursie banku z prowizją jako pozycja (Q-26); limity
  logowania — rozsądne domyślne, można zmieniać (Q-27); ASPIRE010 — Not documented (Q-28).

## Backlog (GitHub Issues, tworzone po zatwierdzeniu raportu)

1. Przenieść parsery importu (Biedronka, Allegro, zdjęcie/OCR) z `ExpenseExplorer.Api` do warstwy
   aplikacji/infrastruktury; Api ma być tylko warstwą wejściową.
2. Ograniczenia CHECK budżetu: usunąć martwe deklaracje (`ck_budget_funds_day`, `ck_budget_items_day`)
   i przywrócić migracją `amount >= 0` dla `budget_items`.
3. Budżet bez agregatu domenowego (asymetria z `Receipt`) — rozważyć agregat.
4. Rozważyć rezygnację z logowania (aplikacja działa tylko w sieci lokalnej).

## Pytania

Wszystkie zadane; odpowiedzi w `answers.md` (Q-01…Q-29).

### `.` (root)
- R1. Czy notka „The application is being rewritten as a Web API…” jest aktualna?
- R2. Skąd „about 300 MB of memory” dla OCR i czy jest aktualne (dotyczy też `ocr/`)?
- R3. Dlaczego `docker-compose.yaml` publikuje port 5432 i trzyma `user`/`password` w pliku?
- R4. Powód `AnalysisMode All` + `TreatWarningsAsErrors` + SonarAnalyzer?
- R5. Dlaczego `postgres:16`?
- R6. Czy zostają „Contributing” i checklista „Features” (plan czy lista gotowych funkcji)?
- R7. Czy `res/` ma dostać README?

### `ocr`
- O1. Dlaczego `http.server`, a nie framework?
- O2. Skąd limit 20 MB i czy musi być równy `MaxPhotoBytes` w API?
- O3. Dlaczego logowanie żądań wyłączone?
- O4. Dlaczego RapidOCR/PaddleOCR, a nie np. Tesseract?
- O5. Czy pole `score` zostaje w kontrakcie?

### `tests`
- T1. Dlaczego tylko projekty testów Api i Domain (testy Application w Api.Tests, Web bez testów)?
- T2. Czy data „dziś” 2026-09-29 ma powód i czy obie wartości muszą być równe?
- T3. Czy `postgres:16` w testach musi odpowiadać wersji produkcyjnej?
- T4. Powód Microsoft Testing Platform zamiast VSTest?
- T5. Czy pliki w `Import/` muszą być zanonimizowanymi prawdziwymi dokumentami i co z nich usuwać?

### `src`
- S1. Ograniczenia CHECK budżetu (wyżej): znany problem / pułapka do naprawy / stan zamierzony?
- S2. Dlaczego parsery importu są w Api i czy nowe też tam?
- S3. Dlaczego budżet (także odczyt) tylko dla editora?
- S4. Dlaczego use case'y to statyczne klasy z portami w argumentach i czy nowe mają tak samo?
- S5. Czy zależność Application → Contracts po stronie odczytu ma być regułą?
- S6. Dlaczego budżet nie ma agregatu (asymetria z `Receipt`)?
- S7. Czy tylko PLN (`Money` bez waluty, „zł” w UI) jest świadomym niezmiennikiem?
- S8. Skąd lockout 5 prób / 5 min i limit 10 logowań/min i czy wolno je zmieniać?
- S9. Dlaczego AppHost wycisza `ASPIRE010`?
