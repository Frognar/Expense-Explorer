# Budget

[↑ Parent](../README.md)

## Purpose
The HTTP endpoints of the household budget under `/api/v1/budget` and the parser from budget requests to
commands. Spending is never entered here: it comes from receipts.

## Contents
- `BudgetEndpoints.cs` — maps the budget routes and calls `BudgetUseCases` / `IBudgetQueries`.
- `BudgetRequestParser.cs` — pure functions from budget requests to commands; all problems reported at once.

## Public API
All routes require the `CanEdit` policy (editors and admins), reading included.
- `GET /periods`, `GET /periods/current` (404 `Budget.NoCurrentPeriod` when no period covers today),
  `GET /periods/{id}`, `POST /periods` (201 with the new period's `BudgetResponse`), `DELETE /periods/{id}`.
- `GET /history?count=` — the last `count` started periods (default 6, 1–24), oldest first.
- `POST|PUT|DELETE /periods/{id}/funds[/{fundId}]`, `POST|PUT|DELETE /periods/{id}/items[/{itemId}]`.
- `GET /groups`, `POST /groups`, `PUT /groups/{id}`, `DELETE /groups/{id}`.
- `PUT /categories` — puts a receipt category into a group or out of every group.
- `GET /template`, `PUT /template`.
Additions answer 201 with `CreatedResponse(Id)`; changes and deletions answer 204.

## Dependencies and flows
Uses [../../ExpenseExplorer.Application/Budget](../../ExpenseExplorer.Application/Budget/README.md),
[../../ExpenseExplorer.Domain/Budget](../../ExpenseExplorer.Domain/Budget/README.md),
[../../ExpenseExplorer.Contracts/Budget](../../ExpenseExplorer.Contracts/Budget/README.md) and
[../Http](../Http/README.md). Mapped in `Routing.cs` under the `CanEdit` policy.

## Decisions, invariants, pitfalls
- Budget is for editors only, reading included. The owner's original assumption was that budget data is
  sensitive; the owner is now considering dropping sign-in altogether (backlog issue).
- Template errors name the line they are on, e.g. `items[2].amount`.
- A fund amount may be negative but not zero; planned amounts must be ≥ 0 (`Money`).
- A missing group position defaults to 0.
