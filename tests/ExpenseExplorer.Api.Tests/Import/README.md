# Import

[↑ Parent](../README.md)

## Purpose
Sample input documents for the receipt import tests in
[ExpenseExplorer.Api.Tests](../README.md). Each file stands for one source the API can import from
(Biedronka e-receipt JSON, an Allegro purchase e-mail, what Claude read from a receipt photo).
Only test data lives here; no code.

## Contents
- `allegro-2026-09-28.eml` — an Allegro "Kupiłeś i zapłaciłeś" e-mail saved as `.eml` with the buyer's
  details replaced: a multipart message whose HTML is quoted-printable UTF-8 and carries the order as
  schema.org JSON-LD. Read by `AllegroImportApiTests`.
- `auchan-2026-09-19.reading.json` — what Claude read from a photo of an Auchan receipt (a `PhotoReading` as
  JSON): 16 items with categories, a 24.00 discount on the toy car, the printed total 273.10. The date is
  synthetic, before the test "today". Read by `PhotoImportApiTests`.
- `biedronka-2026-09-11.json` — a Biedronka e-receipt in the app's JSON format (`header`/`body` with
  `sellLine`, `discountLine` and similar entries), including a bottle deposit and the company's tax number
  (`tin`), by which the store is recognised. Read by `ImportApiTests`.

## Public API
None. The files are copied to the test output directory (`CopyToOutputDirectory="PreserveNewest"` for
`Import\*.json;Import\*.eml` in `../ExpenseExplorer.Api.Tests.csproj`) and the tests open them via
`Path.Combine(AppContext.BaseDirectory, "Import", "<file>")`.

## Dependencies and flows
- `ImportApiTests` posts `biedronka-2026-09-11.json` to `/api/v1/receipts/import/json`.
- `AllegroImportApiTests` posts `allegro-2026-09-28.eml` to `/api/v1/receipts/import/allegro`.
- `PhotoImportApiTests` uploads `auchan-2026-09-19.reading.json` as the "photo" to
  `/api/v1/receipts/import/photo`; the test stand-in `UploadedPhotoReading` (in `../PhotoImportApiTests.cs`)
  deserialises the uploaded bytes as what Claude read instead of calling the Claude API.

## Decisions, invariants, pitfalls
- Only `*.json` and `*.eml` files are copied to the output. A file with another extension needs the
  pattern in `../ExpenseExplorer.Api.Tests.csproj` extended, or the tests will not find it.
- The tests assert exact values read from these files (items, quantities, amounts, totals, dates). Editing a
  file means updating the assertions in the test that reads it.
- New import sample files may be synthetic or real documents with personal data removed (owner's answer).
