# Budget

[↑ Parent](../README.md)

## Purpose
The budget rules that do not depend on storage: a period's length, the names and fund amounts, and the
calculation of a period's state from its plan and the receipts. Storing periods, groups, funds and planned
items is done through `IBudgetStore` in Application and Infrastructure; there is no budget aggregate here.

## Contents
- `BudgetName.cs` — name of a budget group, an income or a planned expense: trimmed, required, at most 100 characters.
- `BudgetPeriod.cs` — the days a budget covers (inclusive), at most 62 days; `MonthFrom`, `Contains`, `Overlaps`, `DaysLeft`.
- `FundAmount.cs` — money coming into a period (positive) or taken out of it (negative); never zero, at most 2 decimal places.
- `BudgetSummary.cs` — `GroupPlan`, `GroupResult` and `BudgetSummary` with the calculation of a period's state.

## Public API
- `BudgetName.Create(string?)`; error codes `BudgetName.Empty`, `BudgetName.TooLong`.
- `BudgetPeriod.Create(start, end)`; error codes `BudgetPeriod.EndBeforeStart`, `BudgetPeriod.TooLong`
  (`MaxDays = 62`). `BudgetPeriod.MonthFrom(start)` gives `start` to the day before the same day a month later.
  `DaysLeft(today)` counts days still to spend, today included: all days before the period, none after it.
- `FundAmount.Create(decimal)`; error codes `FundAmount.Zero`, `Money.TooPrecise`.
- `BudgetSummary.Calculate(period, today, funds, groups, spentByCategory)`:

```csharp
BudgetSummary summary = BudgetSummary.Calculate(period, today, funds, groupPlans, spentByCategory);
decimal free = summary.FreePool;   // Funds − Σ group.Taken − Σ Unassigned
decimal? perDay = summary.PerDay;  // FreePool / DaysLeft, rounded toward zero to 2 places; null when no days are left
```

## Dependencies and flows
Depends on [../Common](../Common/README.md) and on `Money.MaxDecimalPlaces` from
[../Receipts](../Receipts/README.md). Used by
[../../ExpenseExplorer.Application/Budget](../../ExpenseExplorer.Application/Budget/README.md) (commands and
use cases), by the API request parser and by the budget queries in Infrastructure, which feed
`BudgetSummary.Calculate` with the period's funds, groups and the receipt spending per category.

## Decisions, invariants, pitfalls
- Spending comes only from receipts. A group's `Spent` is the sum of its categories' spending;
  `Taken` is the plan or the spending, whichever is more, so overspending a group reduces the free pool.
- Categories that belong to no group are reported in `Unassigned` and also come out of the free pool.
- A fund amount may be negative (for example savings or unpaid leave) but not zero.
- `MaxDays = 62`: the code comment says it is long enough for any month plus a few days of a late pay day.
- There is no budget aggregate (unlike `Receipt` in [../Receipts](../Receipts/README.md)); the store works
  on `Guid`s. The owner considers this a debt to revisit (backlog issue).
