# Photo

[↑ Parent](../README.md)

## Purpose
Import of a photo of a paper receipt: sending the photo to the OCR service, putting the recognised text
pieces back into printed lines, and reading a Polish fiscal receipt ("paragon fiskalny") from those lines.

## Contents
- `ReceiptOcr.cs` — `IReceiptOcr`, `OcrOptions` (`Ocr` section), `HttpReceiptOcr`, `MissingReceiptOcr`, the `OcrResponse` shape and `AddReceiptOcr`.
- `OcrText.cs` — a recognised text piece with the four corners of its box (`OcrText`, `OcrPoint`), its centre, size and slope.
- `PrintedLines.cs` — groups pieces at the same height into lines, read left to right, correcting for a tilted photo.
- `PaperReceiptParser.cs` — reads store, date, item lines, discounts and the printed total; `PaperReceipt` result.
- `PhotoImportLog.cs` — log messages: the lines read (Information) and OCR failures (Error).

## Public API
All `internal`.
- `builder.AddReceiptOcr()` — registers `HttpReceiptOcr` with `Ocr:Url` as base address and `Ocr:Timeout`
  (default 2 minutes) when `Ocr:Url` is set, otherwise `MissingReceiptOcr`.
- `IReceiptOcr.ReadAsync(photo, contentType, ct)` → `Result<IReadOnlyList<OcrText>>`; posts the photo to `ocr`
  relative to `Ocr:Url`.
- `PrintedLines.Of(texts)` → lines of text.
- `PaperReceiptParser.Parse(lines, today)` → `Result<PaperReceipt>` (`Receipt`, `PrintedTotal`,
  `PurchaseDateFound`, `SkippedLines`).

## Dependencies and flows
`POST /api/v1/receipts/import/photo` (in [../../README.md](../../README.md)) → `IReceiptOcr.ReadAsync` → the OCR
service in the repository's `ocr` folder (JSON `lines` with `text` and a 4-point `box`) → `PrintedLines.Of`
→ logged → `PaperReceiptParser.Parse` → `ReceiptUseCases.ImportAsync` → `PhotoImportResponse`.

## Decisions, invariants, pitfalls
- Error codes (target `file`): `Import.OcrUnavailable` (no `Ocr:Url`, or the service failed or timed out),
  `Import.NotAnImage` (the service answered 415), `Import.NothingRead`.
- Without `Ocr:Url` the rest of the app works; only photo import is unavailable.
- The OCR timeout defaults to 2 minutes because, per the code comment, a large photo takes a while on a Raspberry Pi.
- The OCR service also returns a `score` per piece; the API does not read it, but it stays in the contract.
- Item lines follow the legally fixed layout `NAME quantity x unit-price amount VAT-letter`; the amount may be
  glued to the price or missing (then price × quantity), and any single character is accepted as the VAT letter.
  A long name may wrap onto the line above. A discount line (`... -2,50C`) lowers the item above it, never
  beyond its amount.
- Lines that cannot be read are skipped and reported in `SkippedLines` rather than failing the whole receipt.
- Items start after "PARAGON FISKALNY" (or at the first item line if the title was not read) and end at the
  totals block (`SPRZEDAZ`, `SUMA`, `PTU`, `OPUSTY`, `RABATY`, `LACZNIE`); the printed total is the first `SUMA`
  line (not `SUMA PTU`) after that.
- Matching uses capitals without Polish letters, as OCR reads diacritics unreliably; a decimal comma read as a
  dot (or both) is accepted.
- The store is a known chain found in the header (for example `JERONIMO MARTINS` → Biedronka, `DINO` → Dino),
  otherwise the first header line without its legal form, otherwise "Nieznany sklep".
- The date is the first date on the receipt that is not in the future; without one the purchase date is today
  and `PurchaseDateFound` is false. Every item gets the category "Spożywcze".
- The owner reports that currently only receipts from Dino are recognised well.
- The OCR service's upload limit (20 MB) must stay equal to the API's `MaxPhotoBytes` (see [../../README.md](../../README.md)).
