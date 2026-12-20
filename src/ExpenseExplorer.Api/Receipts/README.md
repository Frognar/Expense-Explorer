# Receipts

[↑ Parent](../README.md)

## Purpose
The receipt endpoints under `/api/v1/receipts` (list, read, CSV export, create, change, delete, duplicate,
lines, imports) and the parser from receipt requests to commands. The import parsers themselves are in
[Import/](Import/README.md).

## Contents
- `ReceiptEndpoints.cs` — maps the receipt routes, file size limits and the three import endpoints.
- `ReceiptRequestParser.cs` — pure functions from raw requests to commands; every problem is reported at once, tagged with its field.
- [Import/](Import/README.md) — the JSON import format with its parser and writer, the Allegro e-mail and photo (Claude) imports, and the proportional split.

## Public API
`CanRead`:
- `GET /` (`ReceiptListRequest` → `ReceiptListResponse`), `GET /{id}` → `ReceiptResponse`,
  `GET /{id}/export.csv` → CSV file.

`CanEdit`:
- `POST /` (`CreateReceiptRequest`) → 201 `ReceiptResponse`; `PATCH /{id}` (`UpdateReceiptRequest`) → 200;
  `DELETE /{id}` → 204; `POST /{id}/duplicate` (`DuplicateReceiptRequest`) → 201.
- `POST /{id}/items` (`ReceiptItemRequest`) → 201 `ReceiptItemResponse`; `PUT /{id}/items/{itemId}` → 200;
  `DELETE /{id}/items/{itemId}` → 204.
- `POST /import/json` (JSON, ≤ 1 MB), `POST /import/allegro` (raw e-mail, ≤ 7 MB),
  `POST /import/photo` (image, ≤ 5 MB) — multipart form file named `file`; 201 `ReceiptResponse`
  (`PhotoImportResponse` for a photo).

## Dependencies and flows
Uses [../../ExpenseExplorer.Application/Receipts](../../ExpenseExplorer.Application/Receipts/README.md)
(`ReceiptUseCases`, `IReceiptRepository`, `IReceiptQueries`, `ReceiptCsv`, `ReceiptResponses`),
`INameHistory` for imports, the domain value objects,
[../../ExpenseExplorer.Contracts/Receipts](../../ExpenseExplorer.Contracts/Receipts/README.md) and
[../Http](../Http/README.md). Flow: request → `ReceiptRequestParser` (with `clock.Today()` for dates) →
use case → `ReceiptResponses.From` → HTTP result.

## Decisions, invariants, pitfalls
- The CSV export is UTF-8 with a byte order mark, so spreadsheets show Polish letters correctly.
- Antiforgery is disabled on the import endpoints: requests carry a bearer token, which a forged cross-site
  form cannot add.
- Size limits: `Import.FileTooLarge` (1 MB), `Import.EmailTooLarge` (7 MB, attachments make e-mails large),
  `Import.PhotoTooLarge` (5 MB, the Claude API's limit for one image).
- A missing receipt gives 404 `Receipt.NotFound`; a missing line 404 `Receipt.ItemNotFound`.
- A missing discount is 0; a blank description means none. A purchase date in the future is rejected.
- Field targets in errors: `store`, `purchaseDate`, `item`, `category`, `quantity`, `amount`, `discount`,
  `description`, `receiptId`, `itemId`, `from`, `totalMin`, `page`, `pageSize`; a discount larger than the
  amount is reported on `discount`.
