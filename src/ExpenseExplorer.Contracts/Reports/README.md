# Reports

[↑ Parent](../README.md)

## Purpose
Responses of the report endpoints `GET /api/v1/reports/categories` and `GET /api/v1/reports/monthly`.

## Contents
- `CategoryReportResponse.cs` — `CategoryReportResponse` and `CategoryExpenseResponse`: spending per category between two dates.
- `MonthlyReportResponse.cs` — `MonthlyReportResponse` and `CategoryMonthsResponse`: spending per calendar month.

## Public API
- `CategoryReportResponse(From, To, Categories, Total)` — both dates included, categories largest first.
- `MonthlyReportResponse(Months, Totals, Categories)` — months oldest first; `Totals` and each
  `CategoryMonthsResponse.Totals` have one value per month in the order of `Months`; categories largest first.

## Dependencies and flows
No dependencies. Built by `IReportQueries` (declared in
[../../ExpenseExplorer.Application/Reports](../../ExpenseExplorer.Application/Reports/README.md), implemented
in Infrastructure), served by [../../ExpenseExplorer.Api/Reports](../../ExpenseExplorer.Api/Reports/README.md),
shown by the reports page of [../../ExpenseExplorer.Web](../../ExpenseExplorer.Web/README.md).

## Decisions, invariants, pitfalls
- The monthly report is positional: a value's month is given by its index in `Months`.
