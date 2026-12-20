# ExpenseExplorer.Api

[↑ Parent](../README.md)

## Purpose
The ASP.NET Core host: the HTTP API under `/api/v1` (minimal APIs), authentication and authorization, the
`users` command line, logging and the log panel, receipt imports, and serving the Blazor frontend. It is
meant to be only the entry layer: it parses input, calls Application use cases and ports, and shapes
responses. (The import parsers are an exception, recorded as debt; see [Receipts/Import/](Receipts/Import/README.md).)

## Contents
- `ExpenseExplorer.Api.csproj` — web project; references Infrastructure and Web; JWT bearer, OpenAPI, Scalar, Serilog, WebAssembly server; internals visible to `ExpenseExplorer.Api.Tests`.
- `Program.cs` — builds the app, migrates the database, runs the `users` command line or the HTTP pipeline.
- `Routing.cs` — `MapApi` (route groups and their policies) and `MapFrontendFallback`.
- `LoggingSetup.cs` — Serilog from configuration, and the level of each request log entry.
- `appsettings.json` — Serilog sinks (console, daily CLEF files kept 14 days), `Logs`, `Auth`, `Claude` sections.
- `appsettings.Development.json` — Serilog minimum level `Debug`.
- [Auth/](Auth/README.md) — sign-in endpoints, JWT, refresh cookie, signing key, policies, rate limit, `users` CLI.
- [Budget/](Budget/README.md) — budget endpoints (editors only).
- [Dictionaries/](Dictionaries/README.md) — name lists, usage and renaming.
- [Http/](Http/README.md) — input parsers, `Result` → HTTP and ProblemDetails with `errorCodes`.
- [Logs/](Logs/README.md) — admin log panel over the Serilog files.
- [ReceiptItems/](ReceiptItems/README.md) — the cross-receipt line list.
- [Receipts/](Receipts/README.md) — receipt endpoints, CSV export and imports.
- [Reports/](Reports/README.md) — category and monthly reports.

The `Properties` folder (excluded from the README tree) holds `launchSettings.json` with the `http` profile
(`http://localhost:5080`, Development environment).

## Public API
HTTP, all under `/api/v1`:

| Area | Routes | Policy |
|---|---|---|
| Auth | `/auth/login`, `/auth/refresh`, `/auth/logout`, `/auth/me` | anonymous (`/me`: `CanRead`) |
| Receipts | `/receipts…`, imports, `export.csv` | read `CanRead`, change `CanEdit` |
| Receipt items | `/receipt-items` | `CanRead` |
| Reports | `/reports/categories`, `/reports/monthly` | `CanRead` |
| Dictionaries | `/stores`, `/items`, `/categories`, `/dictionaries/{kind}` | read `CanRead`, rename `CanEdit` |
| Budget | `/budget/…` | `CanEdit` (reading included) |
| Logs | `/logs` | `CanViewLogs` |

Policies: `CanRead` = Reader, Editor, Admin; `CanEdit` = Editor, Admin; `CanViewLogs` = Admin.
Other routes: `GET /health`; in Development also the OpenAPI document and the Scalar reference. An unknown
`/api/v1/...` route answers a 404 ProblemDetails; any other unknown path serves the frontend's `index.html`.

Errors are ProblemDetails with `errorCodes` (field → codes); status from the error type: 401, 404, 409, else 400
(see [Http/](Http/README.md)).

Configuration: `ConnectionStrings:expense-explorer` (required), `Auth:*` ([Auth/](Auth/README.md)),
`Claude:ApiKey` (or `ANTHROPIC_API_KEY`), `Claude:Model`, `Claude:Timeout` ([Receipts/Import/Photo/](Receipts/Import/Photo/README.md)), `Logs:Directory`
([Logs/](Logs/README.md)), `Serilog`.

Command line: `dotnet ExpenseExplorer.Api.dll users …` ([Auth/](Auth/README.md)).

## Dependencies and flows
References [../ExpenseExplorer.Infrastructure](../ExpenseExplorer.Infrastructure/README.md) (and through it
Application, Domain, Contracts) and [../ExpenseExplorer.Web](../ExpenseExplorer.Web/README.md), whose
WebAssembly files it serves. Calls the Claude API (Anthropic SDK) to read receipt photos when a key is set. Started by
[../aspire/AppHost](../aspire/AppHost/README.md) locally and by Docker Compose in deployment; tested by
`tests/ExpenseExplorer.Api.Tests`.

Start-up: configure services → `MigrateDatabaseAsync` → if the arguments start with `users`, run the
command line and exit → otherwise forwarded headers, request logging, exception handler, status code pages,
Blazor files and static files, authentication, authorization, rate limiter, `/health`, `MapApi`, frontend fallback.

Request: endpoint → parser builds a command `Result` → `ToHttpAsync` calls a use case or query from
Application with ports implemented in Infrastructure → response or ProblemDetails.

## Decisions, invariants, pitfalls
- The app runs behind Caddy, which ends HTTPS and sets `X-Forwarded-Proto`/`X-Forwarded-For`. The scheme
  makes the refresh cookie `Secure`; the client address keeps the sign-in rate limit per device. Known
  proxies and networks are cleared and `ForwardLimit` stays 1, so only the address Caddy appended counts.
- The database is migrated on every start, also before the `users` command line.
- Request log levels: an exception or 5xx is Error; a successful request without an endpoint (frontend files)
  is Debug, so page loads do not bury API calls; everything else Information. Each entry carries `UserName`.
- `BadHttpRequestException` keeps its own status code instead of becoming 500.
- Budget is for editors only, logs for admins only (see [Budget/](Budget/README.md)).
- "Today" for date rules is the server's local date (`TimeProvider.System`).
- The photo size limit (5 MB) is the Claude API's limit for one image.
