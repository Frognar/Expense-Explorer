# Receipts

[↑ Parent](../README.md)

## Purpose
Requests and responses of the receipt endpoints under `/api/v1/receipts`: create, change, duplicate,
list, read, lines, and the photo import answer.

## Contents
- `ReceiptRequests.cs` — `CreateReceiptRequest`, `UpdateReceiptRequest`, `DuplicateReceiptRequest`, `ReceiptItemRequest`.
- `ReceiptListRequest.cs` — `ReceiptSortField` and the `ReceiptListRequest` query string.
- `ReceiptResponses.cs` — `ReceiptResponse`, `ReceiptItemResponse`, `ReceiptSummaryResponse`, `ReceiptListResponse`, `PhotoImportResponse`.

## Public API
- `CreateReceiptRequest(Store, PurchaseDate)`; `UpdateReceiptRequest(Store, PurchaseDate)` — fields left
  out stay unchanged; `DuplicateReceiptRequest(PurchaseDate)`.
- `ReceiptItemRequest(Item, Category, Quantity, Amount, Discount, Description)` — `Amount` is the price of
  the whole quantity as printed; `Discount` is taken off that amount.
- `ReceiptListRequest` — `Stores`, `From`, `To`, `TotalMin`, `TotalMax`, `SortBy` (`PurchaseDate`, `Store`,
  `Total`), `Direction`, `Page`, `PageSize` (`DefaultPageSize = 20`, `MaxPageSize = 100`).
- `ReceiptResponse` with `ReceiptItemResponse` lines; `ReceiptSummaryResponse` for lists.
- `ReceiptListResponse(Receipts, TotalCost, TotalDiscount)` — one page plus totals of every matching receipt.
- `PhotoImportResponse(Receipt, PrintedTotal, PurchaseDateFound, SkippedLines)` — `PrintedTotal` should
  equal the receipt total; `SkippedLines` could not be read; when `PurchaseDateFound` is false the
  purchase date is today.

## Dependencies and flows
Depends on [../Common](../Common/README.md). Requests are parsed in
[../../ExpenseExplorer.Api/Receipts](../../ExpenseExplorer.Api/Receipts/README.md); `ReceiptResponse` is
built from the domain by `ReceiptResponses` and read straight from storage by `IReceiptQueries`
([../../ExpenseExplorer.Application/Receipts](../../ExpenseExplorer.Application/Receipts/README.md));
the frontend sends and shows them.

## Decisions, invariants, pitfalls
- Request fields are nullable on purpose: a missing value reaches the API validation and is reported next
  to the other errors instead of failing JSON deserialization.
