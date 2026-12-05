# Persistence

[↑ Parent](../README.md)

## Purpose
The EF Core model of the PostgreSQL database: the `DbContext`, the storage row classes, the shared text
search, the design-time factory and the migrations. Mapping rows to the domain and querying them is done
by the feature folders next to this one.

## Contents
- `ExpenseExplorerDbContext.cs` — Identity `DbContext` with schema `expense`; tables, columns, indexes, keys and check constraints.
- `Rows.cs` — storage shapes: `ReceiptRow`, `ReceiptItemRow`, `NameAliasRow`, `BudgetGroupRow`, `BudgetCategoryRow`, `BudgetPeriodRow`, `BudgetFundRow`, `BudgetItemRow`.
- `TextSearch.cs` — `TextSearch` (SQL functions `expense.search_contains` and `expense.search_similarity`), `TextMatch` and `TextMatchKind`.
- `DesignTimeDbContextFactory.cs` — used only by `dotnet ef` to create migrations; never connects.

The `Migrations` folder (excluded from the README tree) holds the EF Core migrations `Initial`, `Users`,
`AdminRole`, `NameAliases`, `Budget`, `RemoveBudgetDayAndEstimate`, `TextSearch` and the model snapshot.

## Public API
All types are `internal` (visible to `ExpenseExplorer.Api.Tests`).
- `ExpenseExplorerDbContext.Schema = "expense"`; sets `Receipts`, `ReceiptItems`, `RefreshTokens`,
  `NameAliases`, `BudgetGroups`, `BudgetCategories`, `BudgetPeriods`, `BudgetFunds`, `BudgetItems`, plus the
  Identity tables renamed to `users`, `roles`, `user_roles`, `user_claims`, `user_logins`, `user_tokens`,
  `role_claims`.
- `TextSearch.MatchAsync(texts, search, ct)` → `TextMatch`; then `match.Filter(rows, row => row.Name)` and
  `match.BestFirst(rows, row => row.Name)`:

```csharp
TextMatch match = await TextSearch.MatchAsync(names, query.Search, ct);
IQueryable<string> found = match.BestFirst(match.Filter(names, name => name).Distinct(), name => name);
```

## Dependencies and flows
EF Core with Npgsql and ASP.NET Core Identity EF stores. `UserAccount` and `RefreshTokenRow` come from
[../Users](../Users/README.md); `IdentityRoles.All` seeds the roles. Every query and store class in
[../Receipts](../Receipts/README.md), [../ReceiptItems](../ReceiptItems/README.md),
[../Reports](../Reports/README.md), [../Dictionaries](../Dictionaries/README.md),
[../Budget](../Budget/README.md) and [../Users](../Users/README.md) works through this context.
`InfrastructureSetup.MigrateDatabaseAsync` applies the migrations on start.

## Decisions, invariants, pitfalls
- All tables live in the `expense` schema; the migration history is `expense.__ef_migrations_history`.
  The previous app version's tables in `public` stay untouched.
- The `Initial` migration copies `public.receipts` and `public.receipt_items` once, when both exist; the
  old unit price times quantity becomes the line amount, rounded to grosze.
- The code comment says check constraints repeat the domain rules so rows written outside the app cannot
  break them (non-blank names, quantity > 0, amount ≥ 0, 0 ≤ discount ≤ amount, alias kind, period end ≥ start).
- **Pitfall:** the model still declares `ck_budget_funds_day`, `ck_budget_items_day` and
  `ck_budget_items_amount_not_negative` (which refers to `estimate`), but the migration
  `RemoveBudgetDayAndEstimate` dropped the `day` and `estimate` columns, and PostgreSQL dropped those
  constraints with them. The database therefore does not enforce `amount >= 0` on `budget_items`, although
  the model and snapshot say it does. A backlog issue covers removing the dead declarations and restoring the
  check with a migration.
- Budget funds and items with `PeriodId == null` form the template for new periods.
- A category belongs to at most one budget group (`budget_categories` keyed by category); deleting a group
  deletes its category assignments, but a group still used by planned items cannot be deleted (`Restrict`).
- Deleting a receipt deletes its lines; deleting a period deletes its funds and items.
- Text search ignores case and Polish diacritics (`unaccent`); when nothing contains the search and the
  search has at least 3 characters, it matches by `pg_trgm` word similarity ≥ 0.3 (the code says the
  threshold was picked on real item and store names), most similar first. A blank search matches everything.
  The `TextSearch` migration creates both extensions and the functions.
- `TextSearch.Contains` and `Similarity` throw when called in memory; they only work inside EF queries.
