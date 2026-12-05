# Odpowiedzi: audyt dokumentacji (setup)

## Pytania i odpowiedzi

### Q-01 — . (root): notka o rewrite (R1)
**Pytanie:** Notka „The application is being rewritten as a Web API…” — co z nią?
**Opcje:** a) Rewrite zakończony (notka → poprzednia wersja na gałęzi main-2609-archive) b) Usuń notkę c) Nadal aktualna
**Odpowiedź:** Rewrite zakończony
**Data:** 2026-12-05

### Q-02 — . / ocr: „about 300 MB of memory” (R2)
**Pytanie:** Co z liczbą 300 MB dla usługi OCR?
**Opcje:** a) Zmierzone, zostaje b) Usuń liczbę c) Zostaw jako przybliżenie
**Odpowiedź:** Usuń liczbę
**Data:** 2026-12-05

### Q-03 — . (root): port 5432 i dane logowania w docker-compose (R3)
**Pytanie:** Jak opisać publikowany port 5432 i user/password w docker-compose.yaml?
**Opcje:** a) Świadome (sieć domowa) b) Pozostałość — pułapka c) Not documented
**Odpowiedź:** Świadome (sieć domowa)
**Data:** 2026-12-05

### Q-04 — . (root): ścisła analiza kodu (R4)
**Pytanie:** Dlaczego AnalysisMode All, TreatWarningsAsErrors i SonarAnalyzer?
**Opcje:** a) Jakość kodu (każde ostrzeżenie blokuje build; wyjątki tylko w .editorconfig z komentarzem) b) Not documented
**Odpowiedź:** Jakość kodu
**Data:** 2026-12-05

### Q-05 — . (root): postgres:16 (R5)
**Pytanie:** Dlaczego baza to postgres:16, a nie nowsza wersja?
**Opcje:** a) Dane na Pi (zmiana wymaga migracji danych) b) Bez szczególnego powodu c) Not documented
**Odpowiedź:** (Other) „Dane na Pi już są, ale nie sprawdzałem, czy migracja jest konieczna - raczej zapisujemy proste typy”
**Data:** 2026-12-05

### Q-06 — . (root): Contributing i Features (R6)
**Pytanie:** Co z sekcją „Contributing” i checklistą „Features”?
**Opcje:** a) Lista gotowych funkcji b) Checklista = plan c) Gotowe + usuń Contributing
**Odpowiedź:** Gotowe + usuń Contributing (Features jako lista gotowych funkcji bez checkboxów; sekcja Contributing usunięta)
**Data:** 2026-12-05

### Q-07 — . (root): README dla res/ (R7)
**Pytanie:** Czy res/ ma dostać własne README?
**Opcje:** a) Nie (wyłączyć res/ w docs.exclude) b) Tak
**Odpowiedź:** Nie — res/ wyłączony z README (docs.exclude: `res` zamiast `res/imgs`)
**Data:** 2026-12-05

### Q-08 — ocr: http.server zamiast frameworka (O1)
**Pytanie:** Dlaczego usługa OCR używa standardowego http.server, a nie FastAPI/Flask?
**Opcje:** a) Minimalny obraz na Pi b) Not documented
**Odpowiedź:** (Other) „takie rozwiązanie dobrał claude - ocr służy tylko do rozczytania paragonu, obecnie działa dobrze tylko z paragonami z dino”
**Data:** 2026-12-05

### Q-09 — ocr: limit 20 MB (O2)
**Pytanie:** Limit 20 MB w OCR (MAX_IMAGE_BYTES) i w API (MaxPhotoBytes) — jaka reguła?
**Opcje:** a) Muszą być równe b) OCR ≥ API c) Not documented
**Odpowiedź:** Muszą być równe
**Data:** 2026-12-05

### Q-10 — ocr: wyłączone logowanie żądań (O3)
**Pytanie:** Dlaczego logowanie żądań jest wyłączone?
**Opcje:** a) Szum w logach b) Prywatność c) Not documented
**Odpowiedź:** Not documented
**Data:** 2026-12-05

### Q-11 — ocr: wybór silnika RapidOCR/PaddleOCR (O4)
**Pytanie:** Dlaczego RapidOCR z modelami PaddleOCR, a nie np. Tesseract?
**Opcje:** a) Jakość na paragonach b) Jakość + ARM c) Not documented
**Odpowiedź:** (Other) „nie wiem - decyzja claude, dla mnie ważne, że działało z paragonami, które chciałem skanować”
**Data:** 2026-12-05

### Q-12 — ocr: pole score (O5)
**Pytanie:** Pole `score` jest zwracane, ale API go nie czyta. Jak to opisać?
**Opcje:** a) Zostaje w kontrakcie b) Nieużywane, można usunąć
**Odpowiedź:** Zostaje w kontrakcie
**Data:** 2026-12-05

### Q-13 — tests: tylko projekty Api.Tests i Domain.Tests (T1)
**Pytanie:** Dlaczego tylko dwa projekty testowe (Application testowane w Api.Tests, Web bez testów)?
**Opcje:** a) Testy przez API b) Not documented
**Odpowiedź:** Not documented
**Data:** 2026-12-05

### Q-14 — tests: data „dziś” 2026-09-29 (T2)
**Pytanie:** Czy ApiFixture.Today i Given.Today muszą być równe?
**Opcje:** a) Muszą być równe b) Niezależne c) Not documented
**Odpowiedź:** Not documented
**Data:** 2026-12-05

### Q-15 — tests: postgres:16 w testach (T3)
**Pytanie:** Czy wersja Postgresa w testach musi odpowiadać produkcyjnej?
**Opcje:** a) Tak, zmieniane razem b) Nie musi
**Odpowiedź:** Tak, zmieniane razem
**Data:** 2026-12-05

### Q-16 — tests: Microsoft Testing Platform (T4)
**Pytanie:** Dlaczego MTP (xunit.v3.mtp-v2, OutputType=Exe) zamiast VSTest?
**Opcje:** a) Nowy standard .NET 10 b) Not documented
**Odpowiedź:** Nowy standard .NET 10
**Data:** 2026-12-05

### Q-17 — tests/ExpenseExplorer.Api.Tests/Import: pliki testowe (T5)
**Pytanie:** Czy nowe pliki testowe importu muszą być zanonimizowanymi prawdziwymi dokumentami?
**Opcje:** a) Prawdziwe, zanonimizowane b) Dowolne c) Not documented
**Odpowiedź:** (Other) „Dowolne, mogą być syntetyczne, mogą być prawdziwe anonimowe”
**Data:** 2026-12-05

### Q-18 — src/ExpenseExplorer.Infrastructure/Persistence: ograniczenia CHECK budżetu (S1)
**Pytanie:** DbContext deklaruje CHECK-i budżetu, których w bazie już nie ma (brak pilnowania amount >= 0). Jak opisać?
**Opcje:** a) Pułapka do naprawy b) Stan zamierzony
**Odpowiedź:** (Other) „nie wiem” — dopytane osobną kartą (Q-20)
**Data:** 2026-12-05

### Q-19 — src/ExpenseExplorer.Api/Receipts/Import: parsery importu w Api (S2)
**Pytanie:** Parsery importu są w Api. Reguła dla nowych importerów?
**Opcje:** a) Nowe też w Api b) Not documented
**Odpowiedź:** (Other) „do backlogu, powinno być poprawione, nie w api - api tylko warstwa wejściowa aplikacji”
**Data:** 2026-12-05

### Q-20 — src/ExpenseExplorer.Infrastructure/Persistence: ograniczenia CHECK budżetu (dopytanie Q-18)
**Pytanie:** Model EF deklaruje CHECK amount >= 0 dla budget_items, którego w bazie nie ma. Rekomendacja: pułapka + backlog.
**Opcje:** a) Pułapka + backlog (Rekomendowane) b) Tylko pułapka c) Pomiń
**Odpowiedź:** Pułapka + backlog
**Data:** 2026-12-05

### Q-21 — miejsce backlogu
**Pytanie:** Gdzie zapisywać pozycje backlogu z audytu (parsery importu z Api; CHECK-i budżetu)?
**Opcje:** a) GitHub Issues b) Tylko w README c) Sam zapiszę
**Odpowiedź:** GitHub Issues (po zatwierdzeniu raportu)
**Data:** 2026-12-05

### Q-22 — src/ExpenseExplorer.Api/Budget: budżet tylko dla editora (S3, też R-root)
**Pytanie:** Dlaczego budżet, także odczyt, jest tylko dla editora/admina?
**Opcje:** a) Dane wrażliwe b) Not documented
**Odpowiedź:** (Other) „Wstępne założenie było, że to dane wrażliwe, ale po jakimś czasie zacząłem się raczej zastanaiwć, nad całkowitą rezygnacją z logowania - apka uruchomiona tylko w sieci lokalnej”
**Data:** 2026-12-05

### Q-23 — src/ExpenseExplorer.Application: statyczne use case'y (S4)
**Pytanie:** Reguła dla nowych use case'ów (statyczne klasy z portami w argumentach)?
**Opcje:** a) Reguła: tak samo b) Not documented
**Odpowiedź:** Not documented
**Data:** 2026-12-05

### Q-24 — src/ExpenseExplorer.Application: zależność od Contracts (S5)
**Pytanie:** Czy zwracanie DTO z Contracts przez interfejsy zapytań to reguła?
**Opcje:** a) Reguła CQRS-lite (odczyt zwraca kontrakty API, zapis używa tylko typów domeny) b) Not documented
**Odpowiedź:** Reguła CQRS-lite
**Data:** 2026-12-05

### Q-25 — src/ExpenseExplorer.Domain/Budget: brak agregatu budżetu (S6)
**Pytanie:** Budżet nie ma agregatu, paragon ma. Czy to zamierzone?
**Opcje:** a) Not documented b) Dług do backlogu c) Zamierzone
**Odpowiedź:** Dług do backlogu (GitHub Issue)
**Data:** 2026-12-05

### Q-26 — src/ExpenseExplorer.Domain/Receipts: tylko PLN (S7)
**Pytanie:** Czy „tylko PLN” (Money bez waluty, „zł” w UI) to świadomy niezmiennik?
**Opcje:** a) Tak, tylko PLN b) Not documented
**Odpowiedź:** (Other) „ciężko powiedzieć, na ten moment płacę zawsze jako PLN, przy rzeczach za EUR płacę wg kursu swojego banki i dopłacam prowizję za przewalutowanie - co dopisuję do paragonów (np. Licencja JetBrains)”
**Data:** 2026-12-05

### Q-27 — src/ExpenseExplorer.Infrastructure + Api: limity logowania (S8)
**Pytanie:** Skąd lockout 5 prób / 5 min i limit 10 logowań/min z IP; czy wolno zmieniać?
**Opcje:** a) Rozsądne domyślne b) Not documented
**Odpowiedź:** Rozsądne domyślne (można zmieniać)
**Data:** 2026-12-05

### Q-28 — src/aspire/AppHost: NoWarn ASPIRE010 (S9)
**Pytanie:** Dlaczego AppHost.csproj wycisza ASPIRE010?
**Opcje:** a) Not documented b) Znam powód
**Odpowiedź:** Not documented
**Data:** 2026-12-05

### Q-29 — . / src/ExpenseExplorer.Api/Auth: rezygnacja z logowania
**Pytanie:** Czy dodać do backlogu „rozważyć rezygnację z logowania” (aplikacja tylko w sieci lokalnej)?
**Opcje:** a) Tak, issue do rozważenia b) Nie
**Odpowiedź:** Tak, issue do rozważenia; README opisuje obecny stan ról
**Data:** 2026-12-05
