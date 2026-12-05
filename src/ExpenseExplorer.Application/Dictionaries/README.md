# Dictionaries

[↑ Parent](../README.md)

## Purpose
Everything about the names receipts are described with (stores, items, categories): autocomplete queries,
usage listing, renaming with aliases, and the hints that fill imported receipts the way earlier receipts were.

## Contents
- `NameKind.cs` — `Store`, `Item`, `Category`.
- `IDictionaryQueries.cs` — distinct names in use, for autocomplete and filters, and `DictionaryQuery` (default limit 20, at most 1000).
- `IDictionaryEditor.cs` — rename a name everywhere and list names with usage (`NameUsage`).
- `DictionaryCommands.cs` — `RenameName` command and `RenamedName` result.
- `DictionaryUseCases.cs` — `RenameAsync`; `Dictionary.NameNotFound` when no receipt uses the old name.
- `INameHistory.cs` — aliases and the last category of items bought before.
- `NameAliases.cs` — old name → current name per kind, compared trimmed and upper-cased.
- `ImportHints.cs` — applies aliases and last categories to an `ImportReceipt`.

## Public API
- `IDictionaryQueries.StoresAsync/ItemsAsync/CategoriesAsync(DictionaryQuery, ct)` → names.
- `IDictionaryEditor.RenameAsync(RenameName, ct)` → `RenamedName?`; `UsageAsync(kind, query, ct)`.
- `DictionaryUseCases.RenameAsync(editor, command, ct)` → `Result<RenamedName>`.
- `INameHistory.AliasesAsync`, `LastCategoriesAsync(items)`.
- `NameAliases.Resolve(kind, name)`, `NameAliases.Key(name)`, `NameAliases.None`.
- `ImportHints.ApplyAsync(history, receipt, ct)` and the pure `ImportHints.Apply(receipt, aliases, lastCategories)`.

## Dependencies and flows
Depends on the receipt domain and on `ImportReceipt` from [../Receipts](../Receipts/README.md).
Called by [../../ExpenseExplorer.Api/Dictionaries](../../ExpenseExplorer.Api/Dictionaries/README.md); every
import goes through `ReceiptUseCases.ImportAsync`, which calls `ImportHints`. The ports are implemented in
[../../ExpenseExplorer.Infrastructure/Dictionaries](../../ExpenseExplorer.Infrastructure/Dictionaries/README.md).

## Decisions, invariants, pitfalls
- Renaming replaces the name on every receipt and remembers the old one as an alias, in one transaction.
  Renaming to a name already in use merges the two.
- `RenameName.To` has passed its kind's name rules; `From` only has to match a name in use exactly.
- Import hints: a renamed name becomes its new name; an item bought before gets the category of its most
  recent purchase; the import's own category stays only for items never seen before.
- Alias matching ignores letter case, since receipts print names in capitals or not.
- A stored name that no longer passes the domain rules is ignored by `ImportHints`, keeping the imported one.
- Search ignores case and Polish diacritics and falls back to similar names when nothing contains the text;
  an empty search returns the first `Limit` names (implemented in Infrastructure).
