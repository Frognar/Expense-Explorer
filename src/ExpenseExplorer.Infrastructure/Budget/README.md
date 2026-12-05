# Budget

[↑ Parent](../README.md)

## Purpose
Storage of the budget and the budget read model: the implementations of `IBudgetStore` and `IBudgetQueries`.

## Contents
- `BudgetStore.cs` — `IBudgetStore`: periods, funds, planned items, groups, category assignments and the template.
- `BudgetQueries.cs` — `IBudgetQueries`: periods, one period's state, history, the period covering a day, groups and template.

## Public API
`internal` classes registered by `AddInfrastructure`: `BudgetStore` as `IBudgetStore`, `BudgetQueries` as `IBudgetQueries`.

## Dependencies and flows
Implements [../../ExpenseExplorer.Application/Budget](../../ExpenseExplorer.Application/Budget/README.md);
uses [../Persistence](../Persistence/README.md) and `BudgetPeriod`/`BudgetSummary` from
[../../ExpenseExplorer.Domain/Budget](../../ExpenseExplorer.Domain/Budget/README.md).
`BudgetQueries.GetAsync` loads the period's funds and items and all groups, sums receipt spending per
category within the period (amount minus discount), and passes them to `BudgetSummary.Calculate`.
`HistoryAsync` builds each started period the same way, oldest first.

## Decisions, invariants, pitfalls
- The template is the funds and items with `PeriodId == null`. Creating a period copies them into it.
- `ReplaceTemplateAsync` deletes and re-adds the whole template in one transaction and creates missing
  groups (named in the template) after the existing ones.
- New funds and items get the next `Position`; groups are ordered by `Position`, then name.
- Assigning a category to a group upserts it; assigning no group removes the assignment.
- A stored period that breaks `BudgetPeriod` rules makes `PeriodsAsync` throw `InvalidDataException`, and
  `GetAsync` returns `null` for it.
