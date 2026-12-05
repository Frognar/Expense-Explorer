# Budget

[↑ Parent](../README.md)

## Purpose
Budget use cases (periods, funds, planned items, groups, category assignments, template), the storage
port they work through and the read-side query port. Spending is never entered here: it comes from receipts.

## Contents
- `BudgetUseCases.cs` — static use cases that check existence, overlaps and name conflicts and call `IBudgetStore`.
- `BudgetCommands.cs` — `CreatePeriod`, `Fund`, `PlanItem`, `TemplateItem`, `Template`, `Group`, `CategoryGroup`.
- `IBudgetStore.cs` — write-side port; methods answer `false`/`null` when the target does not exist.
- `IBudgetQueries.cs` — read-side port returning Contracts budget responses.
- `BudgetErrors.cs` — `Budget.PeriodNotFound`, `Budget.NoCurrentPeriod`, `Budget.FundNotFound`, `Budget.ItemNotFound`, `Budget.GroupNotFound`, `Budget.GroupNameTaken`, `Budget.GroupInUse`, `Budget.PeriodOverlaps`, `Input.Required` for `start`.

## Public API
- `BudgetUseCases.CreatePeriodAsync`, `DeletePeriodAsync`, `AddFundAsync`, `ChangeFundAsync`,
  `RemoveFundAsync`, `AddItemAsync`, `ChangeItemAsync`, `RemoveItemAsync`, `AddGroupAsync`,
  `ChangeGroupAsync`, `DeleteGroupAsync`, `SetCategoryGroupAsync`, `ReplaceTemplateAsync`.
- `IBudgetStore` — periods, funds, items, groups, category assignment, template; `CreatePeriodAsync`
  copies the template's incomes and planned expenses into the new period; `ReplaceTemplateAsync` creates
  the groups the template names that do not exist yet.
- `IBudgetQueries` — `PeriodsAsync`, `GetAsync(periodId, today)`, `HistoryAsync(count, today)` (the last
  `count` periods that have started, oldest first), `PeriodOnAsync(day)`, `GroupsAsync`, `TemplateAsync`.

## Dependencies and flows
Depends on [../../ExpenseExplorer.Domain/Budget](../../ExpenseExplorer.Domain/Budget/README.md),
`Money`/`CategoryName` from the receipt domain and
[../../ExpenseExplorer.Contracts/Budget](../../ExpenseExplorer.Contracts/Budget/README.md).
Called by [../../ExpenseExplorer.Api/Budget](../../ExpenseExplorer.Api/Budget/README.md); both ports are
implemented in [../../ExpenseExplorer.Infrastructure/Budget](../../ExpenseExplorer.Infrastructure/Budget/README.md).

## Decisions, invariants, pitfalls
- A period without a start follows the last one (the day after the latest end); without an end it lasts a
  month (`BudgetPeriod.MonthFrom`). With no periods yet, a start is required.
- Periods never overlap, so every receipt counts in at most one of them (`Budget.PeriodOverlaps`, 409).
- Group names are unique (`Budget.GroupNameTaken`, 409). A group that still has planned expenses, in a period
  or the template, cannot be deleted (`Budget.GroupInUse`, 409).
- A planned item or category assignment that names a missing group fails validation on `groupId`
  (`Budget.GroupNotFound` as a validation error, not 404).
- The store works on `Guid`s; there is no budget aggregate. The owner considers this a debt (backlog issue).
