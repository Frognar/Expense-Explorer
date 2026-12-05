# ReceiptItems

[↑ Parent](../README.md)

## Purpose
The implementation of `IReceiptItemQueries`: every receipt line joined with its receipt, filtered, sorted
and paged in SQL.

## Contents
- `ReceiptItemQueries.cs` — `ReceiptItemQueries` and its query-side `LineRow` shape.

## Public API
`internal sealed class ReceiptItemQueries : IReceiptItemQueries`, registered by `AddInfrastructure`.

## Dependencies and flows
Implements [../../ExpenseExplorer.Application/ReceiptItems](../../ExpenseExplorer.Application/ReceiptItems/README.md);
uses [../Persistence](../Persistence/README.md) (`TextSearch` for the description filter). Answers
`GET /api/v1/receipt-items`.

## Decisions, invariants, pitfalls
- Unit price (`amount / quantity`, rounded to 4 places) and total (`amount − discount`) are computed in SQL
  the same way as `LinePrice`.
- List filters match exact names; ranges include both ends.
- The description filter uses the shared text search (case and diacritics ignored, similar texts when
  nothing contains it); lines without a description never match it.
- `TotalCost` sums every matching line, not only the page.
- Sorting always ends with `Id`, so paging is stable.
