# ReceiptItems

[↑ Parent](../README.md)

## Purpose
Query and response of `GET /api/v1/receipt-items`, the list of all receipt lines across receipts with
filters, sorting and paging.

## Contents
- `ReceiptItemListRequest.cs` — `ReceiptItemSortField` and the `ReceiptItemListRequest` query string.
- `ReceiptItemListResponse.cs` — `ReceiptItemSummaryResponse` (a line with its receipt) and `ReceiptItemListResponse`.

## Public API
- `ReceiptItemListRequest` — filters `Stores`, `Items`, `Categories` (match any given value), `From`/`To`,
  min/max for `Quantity`, `UnitPrice`, `Amount`, `Discount`, `Total` (ranges include both ends),
  `Description` (part of it, case does not matter); `SortBy`, `Direction`, `Page`, `PageSize`
  (`DefaultPageSize = 20`, `MaxPageSize = 100`).
- `ReceiptItemSortField` — `PurchaseDate`, `Store`, `Item`, `Category`, `Quantity`, `UnitPrice`, `Amount`,
  `Discount`, `Total`, `Description`.
- `ReceiptItemListResponse(PageResponse<ReceiptItemSummaryResponse> Items, decimal TotalCost)` — one page
  plus the total cost of every line matching the filter.

## Dependencies and flows
Depends on [../Common](../Common/README.md). Parsed in
[../../ExpenseExplorer.Api/ReceiptItems](../../ExpenseExplorer.Api/ReceiptItems/README.md), answered by
`IReceiptItemQueries` in Infrastructure, shown by the receipt items page of
[../../ExpenseExplorer.Web](../../ExpenseExplorer.Web/README.md).

## Decisions, invariants, pitfalls
- List filters are arrays because minimal API binds repeated query parameters to arrays
  (the reason given for suppressing CA1819).
