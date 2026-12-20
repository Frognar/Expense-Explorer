# Import

[↑ Parent](../README.md)

## Purpose
Turns a document from outside (a JSON receipt such as the Biedronka e-receipt, an Allegro purchase e-mail, a
photo of a paper receipt) into an `ImportReceipt` command. Every import goes through one JSON format: a JSON
file is read as it is, and an e-mail or a photo is first written in that format and then read by the same
parser. Saving is done by `ReceiptUseCases.ImportAsync`.

## Contents
- `JsonReceiptParser.cs` — reads the JSON import format: the Biedronka app's e-receipt plus optional fields.
- `ReceiptJson.cs` — writes a receipt in that format (`ReceiptJsonLine`), for the Allegro and photo imports.
- `Proportional.cs` — splits an amount over lines in proportion to their values, in whole grosze.
- [Allegro/](Allegro/README.md) — the Allegro purchase e-mail (JSON-LD `Order`).
- [Photo/](Photo/README.md) — photo of a paper receipt read by Claude.

## Public API
All `internal`.
- `JsonReceiptParser.Parse(json, today, timeZone)` → `Result<ImportReceipt>`.
- `ReceiptJson.Write(store, purchaseDate, lines)` → the JSON text.
- `AllegroOrderParser.ToJson(email, timeZone)` and `Parse(email, today, timeZone)` ([Allegro/](Allegro/README.md)).
- `IReceiptPhotoReader` and `PhotoReceiptJson` ([Photo/](Photo/README.md)).
- `Proportional.Split(total, values)` — shares add up to `total` exactly, no share exceeds its line's value,
  leftover grosze go to the lines cut the most (largest remainder). Requires `0 <= total <= values.Sum()`.

The JSON import format:

```json
{
  "store": "Castorama",
  "header": [ { "headerData": { "date": "2026-12-19" } } ],
  "body": [
    { "sellLine": { "name": "Jodła kaukaska cięta", "quantity": "1", "price": 7498, "total": 7498,
                    "category": "Dom", "description": "Na święta" } },
    { "discountLine": { "value": 1000, "isDiscount": true, "isPercent": false } }
  ]
}
```

`store`, `category` and `description` are the additions to the Biedronka format; the rest is as the Biedronka
app writes it (`discountVat` vouchers, `pack` deposits, `sumInCurrency` and other entries).

## Dependencies and flows
Called by the import endpoints in [../README.md](../README.md). `JsonReceiptParser` builds domain values
(`StoreName`, `PurchaseDate`, `Purchase`) and returns `ImportReceipt` from
[../../../ExpenseExplorer.Application/Receipts](../../../ExpenseExplorer.Application/Receipts/README.md);
`ReceiptUseCases.ImportAsync` applies import hints (aliases, last categories) and saves. The Allegro and photo
imports call `ReceiptJson.Write` and then `JsonReceiptParser.Parse`.

## Decisions, invariants, pitfalls
- The parsers live in the Api project, but per the owner Api is meant to be only the entry layer of the
  application, so they do not belong here; moving them to the application or infrastructure layer is
  recorded as debt (backlog issue).
- Every import error has target `file`.
- One format for every import, so a photo or an e-mail is saved exactly like a JSON file and the JSON can be
  logged or written by hand when an import goes wrong (owner's decision).
- Store: the top-level `store`; without it, a file from the Biedronka app is recognised by the tax number of
  Jeronimo Martins (`headerData.tin` `7791011327`) or "BIEDRONKA" in the header text and gets the store
  `Biedronka`; any other file without a store is refused (`Import.MissingStore`).
- Category: `sellLine.category` (or `pack.category`), otherwise `Spożywcze`. Import hints still give an item
  bought before the category it had last time.
- Date: `headerData.date`, either a plain `yyyy-MM-dd` (already the local date) or a moment, which is converted
  to the server's time zone.
- Prices are in grosze (number or string). Discounts belong to the line above them; a voucher is spread over
  all lines in proportion to their value; a bottle deposit becomes a line of its own; a returned deposit lowers
  the whole receipt like a voucher. The printed line total wins over price × quantity. Storno lines and
  surcharges are rejected (`Import.Storno`, `Import.Surcharge`); other codes: `Import.EmptyFile`,
  `Import.InvalidJson`, `Import.MissingStore`, `Import.MissingDate`, `Import.MissingBody`, `Import.NoItems`,
  `Import.DiscountWithoutItem`, `Import.InvalidPrice`, `Import.InvalidDiscount`, `Import.VoucherTooLarge`,
  `Import.InvalidQuantity`, `Import.InvalidAmount`.
- The VAT group letter printed after a Biedronka item name is dropped.
- `ReceiptJson` shortens names, categories, descriptions and the store to the domain's maximum lengths.
