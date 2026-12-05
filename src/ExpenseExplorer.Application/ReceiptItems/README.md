# ReceiptItems

[↑ Parent](../README.md)

## Purpose
The read-side port for the list of receipt lines across all receipts.

## Contents
- `IReceiptItemQueries.cs` — `IReceiptItemQueries`, the generic inclusive `Range<T>`, `ReceiptItemListQuery` and `ReceiptItemAmountFilters`.

## Public API
- `IReceiptItemQueries.ListAsync(ReceiptItemListQuery, ct)` → `ReceiptItemListResponse`.
- `ReceiptItemListQuery` — the validated form of `ReceiptItemListRequest`: ranges are ordered, paging is
  within limits.
- `Range<T>(T? Min, T? Max)` — an inclusive range; either end may be open.

## Dependencies and flows
Depends on [../../ExpenseExplorer.Contracts/ReceiptItems](../../ExpenseExplorer.Contracts/ReceiptItems/README.md).
Built by the parser in [../../ExpenseExplorer.Api/ReceiptItems](../../ExpenseExplorer.Api/ReceiptItems/README.md);
implemented in [../../ExpenseExplorer.Infrastructure/ReceiptItems](../../ExpenseExplorer.Infrastructure/ReceiptItems/README.md).

## Decisions, invariants, pitfalls
None beyond the read-side rule of the project (see [../README.md](../README.md)).
