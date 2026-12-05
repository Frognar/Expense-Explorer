# Dictionaries

[↑ Parent](../README.md)

## Purpose
Bodies of the dictionary endpoints that list and rename the store, item and category names used on receipts.
The plain name lists (`/stores`, `/items`, `/categories`) return bare strings and need no type here.

## Contents
- `DictionaryContracts.cs` — `NameUsageResponse`, `RenameNameRequest` and `RenameNameResponse`.

## Public API
- `NameUsageResponse(string Name, int Uses, DateOnly LastUsed)` — answer of `GET /api/v1/dictionaries/{kind}`;
  `Uses` counts receipts for a store and lines for an item or category.
- `RenameNameRequest(string? From, string? To)` — body of `POST /api/v1/dictionaries/{kind}/rename`.
- `RenameNameResponse(string Name, int Changed, bool Merged)` — `Changed` counts receipts for a store and
  receipt lines for an item or category.

## Dependencies and flows
No dependencies. Used by [../../ExpenseExplorer.Api/Dictionaries](../../ExpenseExplorer.Api/Dictionaries/README.md)
and the Dictionaries page of [../../ExpenseExplorer.Web](../../ExpenseExplorer.Web/README.md).

## Decisions, invariants, pitfalls
- Renaming to a name already in use merges the two; later imports that read the old name get the new one
  (see [../../ExpenseExplorer.Application/Dictionaries](../../ExpenseExplorer.Application/Dictionaries/README.md)).
