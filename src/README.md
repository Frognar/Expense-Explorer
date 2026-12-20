# src

[↑ Parent](../README.md)

## Purpose
All production code of Expense Explorer: a household receipt and budget tracker with an ASP.NET Core API, a
Blazor WebAssembly frontend and PostgreSQL storage, plus the Aspire host for running it locally. Tests are in
`tests/`.

## Contents
- [ExpenseExplorer.Domain/](ExpenseExplorer.Domain/README.md) — receipts, budget rules, user values, `Result`/`Error`; no dependencies.
- [ExpenseExplorer.Contracts/](ExpenseExplorer.Contracts/README.md) — HTTP request/response records shared by API and frontend.
- [ExpenseExplorer.Application/](ExpenseExplorer.Application/README.md) — use cases and ports.
- [ExpenseExplorer.Infrastructure/](ExpenseExplorer.Infrastructure/README.md) — EF Core/PostgreSQL implementations of the ports, Identity, migrations.
- [ExpenseExplorer.Api/](ExpenseExplorer.Api/README.md) — HTTP API, auth, `users` CLI, imports, logs; serves the frontend.
- [ExpenseExplorer.Web/](ExpenseExplorer.Web/README.md) — Blazor WebAssembly frontend (MudBlazor).
- [aspire/](aspire/README.md) — Aspire app host for local runs.

## Public API
- HTTP API under `/api/v1` with roles Reader / Editor / Admin — see
  [ExpenseExplorer.Api/](ExpenseExplorer.Api/README.md).
- The web frontend served at `/` by the API.
- Account management: `dotnet ExpenseExplorer.Api.dll users …`.
- Local run: `dotnet run --project src/aspire/AppHost`.

## Dependencies and flows
Project references:

```
AppHost ──► Api ──► Infrastructure ──► Application ──► Domain
             │                              │
             └──► Web ──► Contracts ◄───────┘
```

- Domain has no dependencies; Application depends on Domain and Contracts; Infrastructure on Application;
  Api on Infrastructure and Web; Web only on Contracts.
- A request goes: frontend (`ExpenseApi`) → Api endpoint (parse into a domain-typed command) → Application
  use case or query port → Infrastructure (EF Core, PostgreSQL) → back as a Contracts response or ProblemDetails.
- Photo imports additionally go from the API to the Claude API (`Claude:ApiKey` or `ANTHROPIC_API_KEY`).

## Decisions, invariants, pitfalls
- Invalid domain states cannot be constructed; errors travel as `Result`/`Error` with stable codes that the
  API returns in `errorCodes` and the frontend translates.
- CQRS-lite: the read side returns Contracts DTOs straight from storage; the write side uses only domain types.
- Amounts have no currency; the UI shows "zł".
- Budget (reading included) is for editors and admins, logs for admins.
- Known debts (backlog issues): import parsers live in Api instead of a lower layer; the database does not
  enforce `amount >= 0` on budget items; the budget has no domain aggregate; dropping sign-in is under
  consideration.
- Build rules for all projects come from the repository's `Directory.Build.props` (analyzers in mode `All`,
  warnings as errors).
