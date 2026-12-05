# Dictionaries

[↑ Parent](../README.md)

## Purpose
HTTP endpoints for the store, item and category names: autocomplete lists, usage lists and renaming.

## Contents
- `DictionaryEndpoints.cs` — `/stores`, `/items`, `/categories`, `/dictionaries/{kind}` and `/dictionaries/{kind}/rename`.
- `DictionaryRequestParser.cs` — parses the kind (`stores`, `items`, `categories`) and the rename request.

## Public API
Under `/api/v1`, `CanRead` unless noted:
- `GET /stores|/items|/categories?search=&limit=` → names (limit default 20, 1–1000).
- `GET /dictionaries/{kind}?search=&limit=` → `NameUsageResponse[]`.
- `POST /dictionaries/{kind}/rename` (`CanEdit`) with `RenameNameRequest` → `RenameNameResponse`.

## Dependencies and flows
Uses [../../ExpenseExplorer.Application/Dictionaries](../../ExpenseExplorer.Application/Dictionaries/README.md),
[../../ExpenseExplorer.Contracts/Dictionaries](../../ExpenseExplorer.Contracts/Dictionaries/README.md) and
[../Http](../Http/README.md).

## Decisions, invariants, pitfalls
- An unknown kind gives 404 `Dictionary.UnknownKind`.
- The new name follows the same rules as on a receipt; the old one only has to be given (trimmed).
  The same old and new name gives `Dictionary.SameName`.
