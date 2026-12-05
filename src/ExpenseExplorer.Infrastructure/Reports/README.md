# Reports

[↑ Parent](../README.md)

## Purpose
The implementation of `IReportQueries`: spending per category for a date range and per calendar month.

## Contents
- `ReportQueries.cs` — `CategoriesAsync` and `MonthlyAsync`.

## Public API
`internal sealed class ReportQueries : IReportQueries`, registered by `AddInfrastructure`.

## Dependencies and flows
Implements [../../ExpenseExplorer.Application/Reports](../../ExpenseExplorer.Application/Reports/README.md);
reads receipts and lines through [../Persistence](../Persistence/README.md).

## Decisions, invariants, pitfalls
- Spending is amount minus discount, grouped by the receipt's purchase date.
- Categories are ordered largest total first, then by name (ordinal).
- The monthly report covers `count` whole calendar months ending with the month of `lastDay`; months
  without spending are zeros, so every category has one value per month.
