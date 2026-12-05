# ReceiptItems

[↑ Parent](../README.md)

## Purpose
The endpoint listing receipt lines across all receipts, and its request parser.

## Contents
- `ReceiptItemEndpoints.cs` — `GET /receipt-items`.
- `ReceiptItemRequestParser.cs` — validates ranges and paging and builds `ReceiptItemListQuery`.

## Public API
- `GET /api/v1/receipt-items` (`CanRead`) with `ReceiptItemListRequest` → `ReceiptItemListResponse`.

## Dependencies and flows
Uses [../../ExpenseExplorer.Application/ReceiptItems](../../ExpenseExplorer.Application/ReceiptItems/README.md),
[../../ExpenseExplorer.Contracts/ReceiptItems](../../ExpenseExplorer.Contracts/ReceiptItems/README.md) and
[../Http](../Http/README.md).

## Decisions, invariants, pitfalls
- A reversed range gives `Input.RangeReversed` on its min field (`from`, `quantityMin`, …).
- Defaults: sort by purchase date, descending; page 1; page size 20 (at most 100).
- List filters are trimmed; blanks and repeats are dropped.
