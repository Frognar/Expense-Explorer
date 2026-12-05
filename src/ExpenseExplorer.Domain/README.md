# ExpenseExplorer.Domain

[↑ Parent](../README.md)

## Purpose
The domain model: receipts and their lines, budget rules, user values, and the `Result`/`Error` types.
It contains only rules that hold regardless of storage, HTTP or UI. It has no project or package
dependencies.

## Contents
- `ExpenseExplorer.Domain.csproj` — project file; no package or project references.
- [Common/](Common/README.md) — `Result<T>`, `Error`, `ErrorType`, `ResultCombine` and the required-text parser.
- [Receipts/](Receipts/README.md) — the `Receipt` aggregate, its lines and value objects (`Money`, `Quantity`, `LinePrice`, names, dates).
- [Budget/](Budget/README.md) — `BudgetPeriod`, `BudgetName`, `FundAmount` and the `BudgetSummary` calculation.
- [Users/](Users/README.md) — `UserName`, `Password` and `UserRole`.

## Public API
- Value objects created through factories that return `Result<T>` (details in each child).
- The `Receipt` aggregate with its methods ([Receipts/](Receipts/README.md)).
- `BudgetSummary.Calculate` ([Budget/](Budget/README.md)).
- `Result<T>`, `Error`, `ErrorType`, `ResultCombine` ([Common/](Common/README.md)).

## Dependencies and flows
No dependencies. Referenced by [../ExpenseExplorer.Application](../ExpenseExplorer.Application/README.md)
and, through it, by Infrastructure and Api; tested by `tests/ExpenseExplorer.Domain.Tests`.
Callers validate input by calling the factories, combine the results with `ResultCombine`, and work with
the resulting valid objects.

## Decisions, invariants, pitfalls
- Invalid states cannot be constructed: value objects and the `Receipt` aggregate have private
  constructors and every factory validates its input; the few public or `internal` constructors accept
  only already valid parts (see [Receipts/](Receipts/README.md)).
- Errors carry a stable `Code` for clients and an `ErrorType` that the API maps to an HTTP status.
- The domain never reads the clock: dates that depend on "today" take it as an argument.
- Amounts have no currency (see [Receipts/](Receipts/README.md)).
- The budget has no aggregate, unlike receipts; this is a known debt (see [Budget/](Budget/README.md)).
