# Allegro

[↑ Parent](../README.md)

## Purpose
Import of the Allegro purchase confirmation e-mail ("Kupiłeś i zapłaciłeś") as one receipt.

## Contents
- `EmailMessage.cs` — reads a raw e-mail (`.eml` or Gmail's "Show original"): HTML bodies through nested multipart, quoted-printable and base64, and the `Date` header.
- `AllegroOrderParser.cs` — reads the schema.org `Order` objects from the JSON-LD scripts of the HTML and writes them as a receipt in the JSON import format.

## Public API
All `internal`.
- `EmailMessage.Read(raw)` → `EmailMessage(HtmlBodies, SentAt)`; text without mail headers is taken as the
  HTML body itself, so a saved page works too.
- `AllegroOrderParser.ToJson(email, timeZone)` → `Result<string>`, the receipt in the JSON import format; store
  `Allegro`, category `Inne`.
- `AllegroOrderParser.Parse(email, today, timeZone)` → `Result<ImportReceipt>`: `ToJson`, then `JsonReceiptParser.Parse`.

## Dependencies and flows
Called by `POST /api/v1/receipts/import/allegro` (see [../../README.md](../../README.md)); uses
`Proportional.Split`, `ReceiptJson` and `JsonReceiptParser` from [../README.md](../README.md); the result goes to
`ReceiptUseCases.ImportAsync`.

## Decisions, invariants, pitfalls
- Only the JSON-LD `Order` is read: the code comment says it is steadier than the visible layout. Scripts
  that are not JSON are skipped.
- Each product line has amount = unit price × quantity (quantity 1 when missing). When the amount paid is more
  than the products, the difference becomes a "Dostawa" line; when it is less (a coupon), the difference is
  spread over the products as discounts in proportion to their amounts.
- A cart from several sellers becomes one receipt, since it was one payment. The seller's name goes into each
  line's description.
- The purchase date is the earliest order date (`d.M.yyyy`, already in Polish time); otherwise the e-mail's
  `Date` header converted to the server's time zone; otherwise `Import.MissingDate`.
- Names are HTML-decoded, spaces collapsed, and shortened to the domain's maximum length.
- The purchase date is written as a plain date, so the JSON parser takes it as the local date; whether it is
  in the future is checked there.
- Error codes (target `file`): `Import.EmptyFile`, `Import.NotAllegroOrder`, `Import.NoItems`,
  `Import.InvalidQuantity`, `Import.InvalidAmount`, `Import.MissingDate`.
