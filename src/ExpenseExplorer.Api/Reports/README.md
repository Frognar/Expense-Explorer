# Reports

[↑ Parent](../README.md)

## Purpose
The report endpoints.

## Contents
- `ReportEndpoints.cs` — `GET /reports/categories` and `GET /reports/monthly`.

## Public API
- `GET /api/v1/reports/categories?from=&to=` (`CanRead`) → `CategoryReportResponse`; without dates it covers
  the current month up to today.
- `GET /api/v1/reports/monthly?months=` (`CanRead`) → `MonthlyReportResponse`; the last `months` calendar
  months, the current one included (default 6, 1–24).

## Dependencies and flows
Uses [../../ExpenseExplorer.Application/Reports](../../ExpenseExplorer.Application/Reports/README.md),
[../../ExpenseExplorer.Contracts/Reports](../../ExpenseExplorer.Contracts/Reports/README.md) and
[../Http](../Http/README.md).

## Decisions, invariants, pitfalls
- A `from` after `to` gives `Input.RangeReversed` on `from`.
