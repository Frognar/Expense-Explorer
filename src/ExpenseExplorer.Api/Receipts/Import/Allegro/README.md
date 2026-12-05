# Allegro

[↑ Parent](../README.md)

## Purpose
Import of the Allegro purchase confirmation e-mail ("Kupiłeś i zapłaciłeś") as one receipt.

## Contents
- `EmailMessage.cs` — reads a raw e-mail (`.eml` or Gmail's "Show original"): HTML bodies through nested multipart, quoted-printable and base64, and the `Date` header.
- `AllegroOrderParser.cs` — reads the schema.org `Order` objects from the JSON-LD scripts of the HTML and builds an `ImportReceipt`.

## Public API
All `internal`.
- `EmailMessage.Read(raw)` → `EmailMessage(HtmlBodies, SentAt)`; text without mail headers is taken as the
  HTML body itself, so a saved page works too.
- `AllegroOrderParser.Parse(email, today, timeZone)` → `Result<ImportReceipt>`; store `Allegro`, category `Inne`.

## Dependencies and flows
Called by `POST /api/v1/receipts/import/allegro` (see [../../README.md](../../README.md)); uses
`Proportional.Split` from [../README.md](../README.md); the result goes to `ReceiptUseCases.ImportAsync`.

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
- Error codes (target `file`): `Import.EmptyFile`, `Import.NotAllegroOrder`, `Import.NoItems`,
  `Import.InvalidQuantity`, `Import.InvalidAmount`, `Import.MissingDate`.
