# Budget

[↑ Parent](../README.md)

## Purpose
Request and response bodies of the budget endpoints under `/api/v1/budget`: periods, incomes and other
fund changes, planned expenses, groups, category assignments, the template and the history of periods.

## Contents
- `BudgetContracts.cs` — every budget request and response record.

## Public API
Requests:
- `CreatePeriodRequest(DateOnly? Start, DateOnly? End)` — without a start the period follows the last one;
  without an end it lasts a month.
- `FundRequest(string? Name, decimal? Amount)` — an income or a change; negative for savings or a smaller income.
- `PlanItemRequest(Guid? GroupId, string? Name, decimal? Amount)`.
- `GroupRequest(string? Name, int? Position)`.
- `CategoryGroupRequest(string? Category, Guid? GroupId)` — no group takes the category out of every group.
- `TemplateRequest(Funds, Items)` with `TemplateItemRequest(string? Group, string? Name, decimal? Amount)` —
  the whole template at once; groups are named and missing ones are created.

Responses:
- `CreatedResponse(Guid Id)` — the id of something just added.
- `PeriodResponse`, `FundResponse`, `PlanItemResponse`, `GroupResponse`.
- `BudgetResponse` — one period: funds, `GroupBudgetResponse` per group (planned, spent, `Remaining`
  negative once over plan, categories, items), `Unassigned` spending (`CategorySpentResponse`),
  `TotalFunds`, `Planned`, `Spent`, `FreePool`, `DaysLeft`, `PerDay`.
- `PeriodResultResponse` with `GroupResultResponse` — one period in short, for comparing periods;
  `OutsideGroups` is spending in categories outside groups.
- `TemplateResponse` with `TemplateItemResponse`.

## Dependencies and flows
No dependencies. Requests are parsed in
[../../ExpenseExplorer.Api/Budget](../../ExpenseExplorer.Api/Budget/README.md); responses are built by
`IBudgetQueries` ([../../ExpenseExplorer.Application/Budget](../../ExpenseExplorer.Application/Budget/README.md),
implemented in Infrastructure) and shown by the budget pages of
[../../ExpenseExplorer.Web](../../ExpenseExplorer.Web/README.md).

## Decisions, invariants, pitfalls
- Every request field is nullable so missing values come back as validation errors, not as defaults.
- Spending is never sent in a request: it is computed from receipts.
- `FreePool` is roughly what will be left at the end of the period (see
  [../../ExpenseExplorer.Domain/Budget](../../ExpenseExplorer.Domain/Budget/README.md)).
