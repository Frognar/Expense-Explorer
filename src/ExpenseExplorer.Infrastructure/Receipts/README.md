# Receipts

[↑ Parent](../README.md)

## Purpose
Storage of the `Receipt` aggregate and the receipt read queries: the implementations of
`IReceiptRepository` and `IReceiptQueries`, and the row ↔ domain mapping.

## Contents
- `ReceiptRepository.cs` — `IReceiptRepository`: keeps each loaded receipt next to its tracked row and copies the domain state onto it before saving.
- `ReceiptMapping.cs` — pure translations between `ReceiptRow`/`ReceiptItemRow` and the domain.
- `ReceiptQueries.cs` — `IReceiptQueries`: one receipt, and the filtered, sorted, paged list with totals.

## Public API
`internal` classes registered by `AddInfrastructure`: `ReceiptRepository` as `IReceiptRepository`,
`ReceiptQueries` as `IReceiptQueries`. `ReceiptMapping.ToDomain`, `ToNewRow`, `CopyTo`.

## Dependencies and flows
Implements ports from [../../ExpenseExplorer.Application/Receipts](../../ExpenseExplorer.Application/Receipts/README.md);
uses [../Persistence](../Persistence/README.md) and the domain from
[../../ExpenseExplorer.Domain/Receipts](../../ExpenseExplorer.Domain/Receipts/README.md).
Write: `FindAsync` loads rows with lines → `ReceiptMapping.ToDomain` → the use case changes the aggregate →
`SaveChangesAsync` copies header and lines (changed, added, removed, positions) back onto the rows.
Read: `GetAsync` maps through the domain and `ReceiptResponses.From`; `ListAsync` projects to a summary
row and filters, sorts and pages in SQL.

## Decisions, invariants, pitfalls
- Stored rows are checked with the same rules as user input; a row that breaks them throws
  `InvalidDataException` naming the receipt and the error codes, instead of hiding the bad data.
- A stored purchase date is only checked to be valid, not against today (it was checked when saved).
- Lines keep their order through `Position`.
- Totals in SQL are computed as amount minus discount, the same as `LinePrice.Total`.
- Sorting always ends with `Id`, so paging is stable when many receipts share the sort key.
- Store filters match exact names.
