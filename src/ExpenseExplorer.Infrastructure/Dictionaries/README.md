# Dictionaries

[↑ Parent](../README.md)

## Purpose
Storage side of the name dictionaries: distinct names for autocomplete, usage counts, renaming with
aliases, and the name history used by imports.

## Contents
- `DictionaryQueries.cs` — `IDictionaryQueries`: distinct store, item and category names matching a search.
- `DictionaryEditor.cs` — `IDictionaryEditor`: rename in one transaction, and names with usage counts and last use.
- `NameHistory.cs` — `INameHistory`: all aliases, and the last category of given items.
- `NameColumns.cs` — maps `NameKind` to the stored codes `store`, `item`, `category` and back.

## Public API
`internal` classes registered by `AddInfrastructure`: `DictionaryQueries`, `DictionaryEditor`, `NameHistory`.

## Dependencies and flows
Implements [../../ExpenseExplorer.Application/Dictionaries](../../ExpenseExplorer.Application/Dictionaries/README.md);
uses [../Persistence](../Persistence/README.md) (`TextSearch`, `name_aliases`, `budget_categories`).

## Decisions, invariants, pitfalls
- A rename replaces the name on every receipt or line, records the alias and, for a category, moves its
  budget group assignment, all in one transaction. It returns `null` (nothing changed) when no row used the old name.
- Aliases: the old name now leads to the new one, and so does every older name that led to the old one; the
  new name stops being an alias of anything else. Aliases are stored upper-cased.
- When a renamed category is merged into one that is already in a budget group, the group of the name kept wins.
- Last category of an item: the latest purchase wins; on the same day the category used more often wins.
- All aliases are read at once; the code comment says a household has few renames.
- Searches use the shared text search; similar matches come most similar first, otherwise names are alphabetical.
