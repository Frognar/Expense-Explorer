# ExpenseExplorer.Contracts

[↑ Parent](../README.md)

## Purpose
The HTTP contract of the API: request and response records for every endpoint, shared by the server and
the Blazor frontend. It holds data shapes only, no logic and no validation.

## Contents
- `ExpenseExplorer.Contracts.csproj` — project file; no package or project references.
- [Auth/](Auth/README.md) — sign-in requests and session/current-user responses.
- [Budget/](Budget/README.md) — budget periods, funds, planned items, groups, template and history.
- [Common/](Common/README.md) — `PageResponse<T>` and `SortDirection`.
- [Dictionaries/](Dictionaries/README.md) — name usage and rename bodies.
- [Logs/](Logs/README.md) — log panel query and entries.
- [ReceiptItems/](ReceiptItems/README.md) — the cross-receipt line list query and response.
- [Receipts/](Receipts/README.md) — receipt requests, responses, list query and photo import answer.
- [Reports/](Reports/README.md) — category and monthly reports.

## Public API
Records in the namespaces `ExpenseExplorer.Contracts.<Area>`; each child lists its types and endpoints.
Page sizes: receipts and receipt items default 20, at most 100; logs default 50, at most 200.

## Dependencies and flows
No dependencies. Referenced by [../ExpenseExplorer.Application](../ExpenseExplorer.Application/README.md)
(query interfaces return these responses), by [../ExpenseExplorer.Api](../ExpenseExplorer.Api/README.md)
through Infrastructure and Application, and by [../ExpenseExplorer.Web](../ExpenseExplorer.Web/README.md),
which depends on nothing else in the solution.

## Decisions, invariants, pitfalls
- Request fields are nullable on purpose, so missing values are reported as validation errors together with
  the other errors, instead of failing deserialization or becoming defaults.
- The read side of the application returns these records directly (the CQRS-lite rule described in
  [../ExpenseExplorer.Application](../ExpenseExplorer.Application/README.md)); changing a record changes the
  API and the frontend at once.
