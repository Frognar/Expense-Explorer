# Import

[↑ Parent](../README.md)

## Purpose
Parsers that turn a document from outside (a Biedronka e-receipt, an Allegro purchase e-mail, a photo of a
paper receipt) into an `ImportReceipt` command, plus the proportional split they share. Saving is done by
`ReceiptUseCases.ImportAsync`.

## Contents
- `BiedronkaReceiptParser.cs` — reads the JSON e-receipt from the Biedronka app.
- `Proportional.cs` — splits an amount over lines in proportion to their values, in whole grosze.
- [Allegro/](Allegro/README.md) — the Allegro purchase e-mail (JSON-LD `Order`).
- [Photo/](Photo/README.md) — photo of a paper receipt through the OCR service.

## Public API
All `internal`.
- `BiedronkaReceiptParser.Parse(json, today, timeZone)` → `Result<ImportReceipt>`; store `Biedronka`,
  category `Spożywcze`.
- `AllegroOrderParser.Parse(email, today, timeZone)` ([Allegro/](Allegro/README.md)).
- `PaperReceiptParser.Parse(lines, today)` and `IReceiptOcr` ([Photo/](Photo/README.md)).
- `Proportional.Split(total, values)` — shares add up to `total` exactly, no share exceeds its line's value,
  leftover grosze go to the lines cut the most (largest remainder). Requires `0 <= total <= values.Sum()`.

## Dependencies and flows
Called by the import endpoints in [../README.md](../README.md). Each parser builds domain values
(`StoreName`, `PurchaseDate`, `Purchase`) and returns `ImportReceipt` from
[../../../ExpenseExplorer.Application/Receipts](../../../ExpenseExplorer.Application/Receipts/README.md);
`ReceiptUseCases.ImportAsync` applies import hints (aliases, last categories) and saves.

## Decisions, invariants, pitfalls
- The parsers live in the Api project, but per the owner Api is meant to be only the entry layer of the
  application, so they do not belong here; moving them to the application or infrastructure layer is
  recorded as debt (backlog issue).
- Every import error has target `file`.
- Biedronka: prices are in grosze (number or string). Discounts belong to the line above them; a voucher is
  spread over all lines in proportion to their value; a bottle deposit becomes a line of its own; a returned
  deposit lowers the whole receipt like a voucher. The printed line total wins over price × quantity. The
  date is converted to the server's time zone. Storno lines and surcharges are rejected (`Import.Storno`,
  `Import.Surcharge`); other codes: `Import.EmptyFile`, `Import.InvalidJson`, `Import.MissingDate`,
  `Import.MissingBody`, `Import.NoItems`, `Import.DiscountWithoutItem`, `Import.InvalidPrice`,
  `Import.InvalidDiscount`, `Import.VoucherTooLarge`, `Import.InvalidQuantity`, `Import.InvalidAmount`.
- The VAT group letter printed after a Biedronka item name is dropped.
