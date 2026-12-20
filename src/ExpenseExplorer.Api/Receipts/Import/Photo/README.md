# Photo

[↑ Parent](../README.md)

## Purpose
Import of a photo of a paper receipt: Claude reads the photo, choosing each item's category from those already
in the app, and the reading is written in the JSON import format and imported like a JSON file.

## Contents
- `ReceiptPhotoReader.cs` — `IReceiptPhotoReader` and what it returns: `PhotoReading` (store, date, lines,
  printed total, unreadable lines) and `PhotoReadingLine`.
- `ClaudeReceiptReader.cs` — `ClaudeOptions` (`Claude` section), `ClaudeReceiptReader` (the prompt and the call),
  `MissingReceiptPhotoReader` and `AddReceiptPhotoReader`.
- `PhotoReceipt.cs` — `PhotoReceiptJson`: a reading to JSON and back through `JsonReceiptParser`; `PhotoReceipt` result.
- `PhotoImportLog.cs` — log messages: tokens used, the JSON written (Information) and Claude failures (Error).

## Public API
All `internal`.
- `builder.AddReceiptPhotoReader()` — registers `ClaudeReceiptReader` with a singleton `AnthropicClient` when
  `Claude:ApiKey` or `ANTHROPIC_API_KEY` is set, otherwise `MissingReceiptPhotoReader`.
- `IReceiptPhotoReader.ReadAsync(photo, contentType, categories, ct)` → `Result<PhotoReading>`.
- `PhotoReceiptJson.Write(reading, today)` → `(Json, PurchaseDateFound)`;
  `PhotoReceiptJson.Parse(json, reading, purchaseDateFound, today, timeZone)` → `Result<PhotoReceipt>`
  (`Receipt`, `PrintedTotal`, `PurchaseDateFound`, `SkippedLines`).

## Dependencies and flows
`POST /api/v1/receipts/import/photo` (in [../../README.md](../../README.md)) → the app's categories from
`IDictionaryQueries` → `IReceiptPhotoReader.ReadAsync` → Claude API (`claude-opus-5-5`, structured output in the
shape of `PhotoReading`) → `PhotoReceiptJson.Write` → logged → `JsonReceiptParser.Parse` →
`ReceiptUseCases.ImportAsync` → `PhotoImportResponse`.

## Decisions, invariants, pitfalls
- Claude replaced the local OCR service, which read only Dino receipts well (owner's decision). Photos leave
  the home network; the cost is paid from the owner's Claude API credits (a few cents a photo).
- The answer is a structured output, so it always parses; the SDK builds its schema from `PhotoReading`'s
  properties, not from their comments, so what each field means is written in the prompt.
- Claude names items readably (abbreviations expanded, sentence case, proper nouns capitalized), picks a
  category from the list or a new short one, and puts a discount on the item it belongs to.
- A request Claude declines for policy reasons is retried on the server's default fallback model
  (`server-side-fallback-2026-07-01` beta, `fallbacks: "default"`).
- Error codes (target `file`): `Import.PhotoReaderUnavailable` (no key, or the API failed),
  `Import.NotAnImage` (not JPEG, PNG, WebP or GIF), `Import.PhotoNotRead` (refused or cut off),
  `Import.NothingRead` (no lines).
- Without a key the rest of the app works; only photo import is unavailable.
- A missing store becomes "Nieznany sklep". A missing date, or one after today, becomes today and
  `PurchaseDateFound` is false.
- Import hints still apply: an item bought before gets the category it had last time, not Claude's choice.
- The timeout defaults to 3 minutes, as a long receipt takes Claude a while.
