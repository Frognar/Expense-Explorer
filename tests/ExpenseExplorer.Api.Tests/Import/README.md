# Import

[↑ Parent](../README.md)

## Purpose
Sample input documents for the receipt import tests in
[ExpenseExplorer.Api.Tests](../README.md). Each file stands for one source the API can import from
(Biedronka e-receipt JSON, an Allegro purchase e-mail, the OCR service's answer for a receipt photo).
Only test data lives here; no code.

## Contents
- `allegro-2026-09-28.eml` — an Allegro "Kupiłeś i zapłaciłeś" e-mail saved as `.eml` with the buyer's
  details replaced: a multipart message whose HTML is quoted-printable UTF-8 and carries the order as
  schema.org JSON-LD. Read by `AllegroImportApiTests`.
- `biedronka-2026-09-11.json` — a Biedronka e-receipt in the app's JSON format (`header`/`body` with
  `sellLine`, `discountLine` and similar entries), including a bottle deposit. Read by `ImportApiTests`.
- `dino-2026-10-01.ocr.json` — what the OCR service answered for a photo of a crumpled Dino receipt:
  `lines`, each with `text`, `score` and `box`. Read by `PhotoImportApiTests`.

## Public API
None. The files are copied to the test output directory (`CopyToOutputDirectory="PreserveNewest"` for
`Import\*.json;Import\*.eml` in `../ExpenseExplorer.Api.Tests.csproj`) and the tests open them via
`Path.Combine(AppContext.BaseDirectory, "Import", "<file>")`.

## Dependencies and flows
- `ImportApiTests` posts `biedronka-2026-09-11.json` to `/api/v1/receipts/import/biedronka`.
- `AllegroImportApiTests` posts `allegro-2026-09-28.eml` to `/api/v1/receipts/import/allegro`.
- `PhotoImportApiTests` uploads `dino-2026-10-01.ocr.json` as the "photo" to
  `/api/v1/receipts/import/photo`; the test stand-in `UploadedOcrResponse` (in `../PhotoImportApiTests.cs`)
  deserialises the uploaded bytes as the OCR answer instead of calling the OCR service.

## Decisions, invariants, pitfalls
- Only `*.json` and `*.eml` files are copied to the output. A file with another extension needs the
  pattern in `../ExpenseExplorer.Api.Tests.csproj` extended, or the tests will not find it.
- The tests assert exact values read from these files (items, quantities, amounts, totals, dates). Editing a
  file means updating the assertions in the test that reads it.
- The Dino file is dated 2026-10-01, after the fixed test "today" (2026-09-29, see
  [../README.md](../README.md)); `Date_after_today_is_not_trusted_and_today_is_used` relies on that.
- New import sample files may be synthetic or real documents with personal data removed (owner's answer).
