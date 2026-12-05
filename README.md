# Expense-Explorer

## Purpose

Expense Explorer is a simple expense tracking application designed to run on a home server, allowing users to
manage their receipts and track expenses conveniently. It is a household receipt and budget tracker: an
ASP.NET Core Web API (.NET 10) with a Blazor WebAssembly frontend, PostgreSQL storage and a separate Python
service that reads the text of receipt photos.

This root level holds the solution, the shared build settings and the deployment files. Production code is in
`src/`, tests in `tests/`, the OCR service in `ocr/`.

## Contents

- `.dockerignore` — files kept out of the Docker build context (build output, IDE files, `README.md`, `LICENSE` and others).
- `.editorconfig` — C# formatting (4 spaces, LF, final newline, file-scoped namespaces) and the analyzer rules switched off, globally, for `tests/**.cs` and for `src/ExpenseExplorer.Web/**.cs`; migrations are marked as generated code.
- `.gitignore` — ignores IDE folders, `bin`/`obj`, `logs/`, `keys/` and the factory's run and worktree folders.
- `.ignore` — keeps `docs/factory/` out of search tools.
- `Directory.Build.props` — build settings of every .NET project: `net10.0`, nullable, implicit usings, analyzers at `latest` in mode `All`, warnings (also code-style) as errors, XML documentation file, `SonarAnalyzer.CSharp`.
- `Directory.Packages.props` — central package versions (ASP.NET Core and EF Core 10, Npgsql, Serilog, Scalar, MudBlazor, Aspire, test packages, SonarAnalyzer).
- `Dockerfile` — builds and publishes `ExpenseExplorer.Api` (which includes the frontend) on the .NET 10 SDK and runs it on the ASP.NET 10 runtime on port 8080.
- `docker-compose.yaml` — the deployment: services `db` (`postgres:16`), `api` and `ocr`, volumes for database data, logs and the token signing key.
- `dotnet-tools.json` — local tool `dotnet-ef` 10.0.14.
- `ExpenseExplorer.slnx` — the solution: the `src` projects, the AppHost, the two test projects and the solution items.
- `global.json` — .NET SDK 10.0.100 (roll forward to the latest feature band) and `Microsoft.Testing.Platform` as the test runner.
- `LICENSE` — MIT licence.
- [ocr/](ocr/README.md) — Python HTTP service (RapidOCR with PaddleOCR models) that reads the text of receipt photos for the API.
- [src/](src/README.md) — all production code: Domain, Contracts, Application, Infrastructure, Api, Web and the Aspire app host.
- [tests/](tests/README.md) — integration tests of the API over PostgreSQL and unit tests of the domain.

Not in the README tree: `res/` (the logo), `.aspire/` (`settings.json` pointing the Aspire CLI to
`src/aspire/AppHost/AppHost.csproj`), `.github/` (CI and deployment workflow) and `docs/factory/`.

## Public API

- **Web app and HTTP API**: the API serves the frontend (Blazor WebAssembly with MudBlazor, mobile first;
  [src/ExpenseExplorer.Web/](src/ExpenseExplorer.Web/README.md)) at `/` and the HTTP API under `/api/v1`, on port 8080
  in Docker Compose. Routes, roles and policies: [src/ExpenseExplorer.Api/](src/ExpenseExplorer.Api/README.md).
- **Accounts command line**: `dotnet ExpenseExplorer.Api.dll users …` (see [Accounts](#accounts)).
- **Local run** with PostgreSQL and the OCR service: `dotnet run --project src/aspire/AppHost`
  ([src/aspire/](src/aspire/README.md)).
- **Tests**: `dotnet test --solution ExpenseExplorer.slnx` (the API tests need Docker; [tests/](tests/README.md)).
- **OCR service**: `GET /health`, `POST /ocr` on port 8000, reachable only by the API ([ocr/](ocr/README.md)).
- **Configuration** read by the API: `ConnectionStrings:expense-explorer` (required), `Auth:*`, `Ocr:Url`,
  `Ocr:Timeout`, `Logs:Directory`, `Serilog`.

## Dependencies and flows

Project references inside `src` (details in [src/](src/README.md)):

```
AppHost ──► Api ──► Infrastructure ──► Application ──► Domain
             │                              │
             └──► Web ──► Contracts ◄───────┘
```

- A request goes: frontend → Api endpoint (parsed into a domain-typed command) → Application use case or query
  port → Infrastructure (EF Core, PostgreSQL) → back as a Contracts response or ProblemDetails with `errorCodes`.
- A photo import goes: frontend → API (rejects files over 20 MB) → OCR service `POST /ocr` → the API rebuilds the
  printed lines and parses the receipt ([ocr/](ocr/README.md)).
- Deployment (`docker-compose.yaml`): `db` → `api` (waits until Postgres is healthy, migrates the database on
  start, `TZ=Europe/Warsaw`, `Ocr__Url=http://ocr:8000/`) → `ocr` (no published port). Locally the Aspire app host
  starts the same three parts.
- Tests: `tests/ExpenseExplorer.Api.Tests` runs the API in memory against PostgreSQL in a Testcontainers
  container; `tests/ExpenseExplorer.Domain.Tests` tests the domain alone.
- Every .NET project takes its build settings from `Directory.Build.props` and its package versions from
  `Directory.Packages.props`.

## Decisions, invariants, pitfalls

- **Strict code analysis** (`AnalysisMode` `All`, `TreatWarningsAsErrors`, SonarAnalyzer): chosen for code
  quality, so every warning breaks the build. Rules are switched off in `.editorconfig`, each under a comment
  naming the rule; single cases use `SuppressMessage` with a justification.
- **Invalid domain states cannot be constructed**; errors travel as `Result`/`Error` with stable codes that the
  API returns in `errorCodes` and the frontend translates ([src/](src/README.md)).
- **CQRS-lite**: the read side returns Contracts DTOs straight from storage; the write side uses only domain types.
- **Amounts have no currency; the UI shows "zł".** The owner pays in PLN; a purchase in a foreign currency is
  entered at the bank's exchange rate, and the currency conversion fee is added to the receipt as its own line.
- **Three roles**: Reader, Editor, Admin. Readers browse receipts, lines, reports and dictionaries; editors also
  change data and use the budget (reading included); admins also see the log panel. The budget was restricted
  because it was first treated as sensitive data; dropping sign-in altogether is under consideration, since the
  app runs only on the local network (backlog issue).
- **"Today"** for date rules is the server's local date; Docker Compose sets `TZ=Europe/Warsaw`.
- **The 20 MB photo limit** must be equal in the OCR service and the API.
- **Photo import works well only for receipts from Dino** at the moment. The OCR service's `http.server` and
  RapidOCR/PaddleOCR were picked by Claude; the criterion was that it worked on the receipts the owner scanned.
- **`docker-compose.yaml` publishes port 5432 and keeps the database user and password in the file** — deliberate,
  the app runs on a home network.
- **`postgres:16`**: the data already lives on the Pi; whether a newer major version would need a data migration
  has not been checked. The tests use the same version and change together with production.
- **The database is migrated on every API start.** The first migration copies the previous version's tables once.
- **Known debts** (backlog issues): import parsers live in `ExpenseExplorer.Api` instead of a lower layer (the
  API should be only the entry layer); the EF model declares budget CHECK constraints that no longer exist in the
  database, so `amount >= 0` on budget items is not enforced; the budget has no domain aggregate; dropping
  sign-in is under consideration.

## About

<p align="center">
    <img alt="Expense-Explorer-Logo" src="res/imgs/Expense-Explorer-Logo-512.png">
</p>

[![.net workflow](https://github.com/Frognar/Expense-Explorer/actions/workflows/dotnet.yml/badge.svg?branch=main)](https://github.com/Frognar/Expense-Explorer/actions/workflows/dotnet.yml)
[![License](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
![GitHub Repo stars](https://img.shields.io/github/stars/frognar/expense-explorer?style=flat)

## Note

The rewrite as a Web API (ASP.NET Core, .NET 10) with a Blazor WebAssembly frontend is finished.
The previous version is kept on the [`main-2609-archive`](https://github.com/Frognar/Expense-Explorer/tree/main-2609-archive) branch.

## Deployment

The app runs on the home server with Docker Compose (`docker-compose.yaml`): PostgreSQL, the API, which also
serves the frontend on port 8080, and the OCR service for receipt photos (reachable only by the API).
Photos are read on the server; nothing leaves the home network. Without `Ocr__Url` the app works, only importing
photos is unavailable.
It is meant to sit behind a reverse proxy that terminates HTTPS (Caddy on the Pi); the API trusts its
`X-Forwarded-Proto` and `X-Forwarded-For` headers.

Deploying is manual: **Actions > .NET > Run workflow** on `main`. The job on the self-hosted runner:

1. dumps the database to `~/expense-explorer-backups/<timestamp>.sql.gz` (the 20 newest are kept),
2. runs `docker compose up -d --build --remove-orphans`.

On the first start the API creates its tables in the `expense` schema and copies receipts from the previous
version's `public.receipts` and `public.receipt_items` (once; the old tables are left untouched).
Then create the accounts (see below).

To restore a backup: `gunzip -c <file>.sql.gz | docker exec -i expense-explorer-db psql -U user -d expense_explorer` (into an empty database).

## Accounts

There is no sign-up. Accounts are managed from the command line, which asks for the password:

```sh
docker exec -it expense-explorer-api dotnet ExpenseExplorer.Api.dll users add jan editor
docker exec -it expense-explorer-api dotnet ExpenseExplorer.Api.dll users list
```

Commands: `users list`, `users add <name> <reader|editor|admin>`, `users password <name>`,
`users role <name> <reader|editor|admin>`, `users remove <name>`.
A reader can browse receipts, lines, reports and dictionaries; an editor can also change data and use the
budget; an admin can also view the logs. Locally, run the same commands with
`dotnet run --project src/ExpenseExplorer.Api -- users ...`.
Details: [src/ExpenseExplorer.Api/Auth/](src/ExpenseExplorer.Api/Auth/README.md).

## Features

- **Receipt Management:** Add, edit, duplicate and delete receipts.
- **Purchase Management:** Add, edit, duplicate and delete purchases (lines) of a receipt.
- **Browse Receipts:** View and search through receipts based on store, date, and total amount.
- **Browse Purchases:** Every receipt line with filters on store, item, category, date, price, quantity, discount, total and description.
- **Browse Stores, Items, and Categories:** View stores, items and categories with their usage, and rename them.
- **Reporting:** Category-wise expense reports for a given date range, monthly reports, and the history of budget periods.
- **Budget:** Budget periods with funds, groups of categories, planned items and spending taken from receipts; a template for new periods.
- **Export and Import:** Export a receipt to CSV; import a Biedronka e-receipt (JSON), an Allegro purchase e-mail, or a photo of a paper receipt (at the moment recognised well only for Dino receipts). After a photo the app shows whether the lines add up to the total printed on the receipt and which lines it could not read.
- **Accounts:** Sign-in with three roles: reader, editor and admin.
- **Logs:** A log panel for admins with the application's log entries of a day, filtered by level and text.
- **Languages and theme:** Polish and English, light and dark theme (Polish and dark by default).

## License

This project is licensed under the [MIT License](LICENSE). Feel free to use, modify, and distribute as per the terms of the license.
