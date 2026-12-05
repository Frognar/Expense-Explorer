# Reports

[↑ Parent](../README.md)

## Purpose
The read-side port for the spending reports.

## Contents
- `IReportQueries.cs` — `CategoriesAsync` and `MonthlyAsync`.

## Public API
- `CategoriesAsync(start, end, ct)` → `CategoryReportResponse` — spending per category between two dates.
- `MonthlyAsync(lastDay, count, ct)` → `MonthlyReportResponse` — spending per category in `count` calendar
  months up to the month containing `lastDay`.

## Dependencies and flows
Depends on [../../ExpenseExplorer.Contracts/Reports](../../ExpenseExplorer.Contracts/Reports/README.md).
Called by [../../ExpenseExplorer.Api/Reports](../../ExpenseExplorer.Api/Reports/README.md); implemented in
[../../ExpenseExplorer.Infrastructure/Reports](../../ExpenseExplorer.Infrastructure/Reports/README.md).

## Decisions, invariants, pitfalls
None.
