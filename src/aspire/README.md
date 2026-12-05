# aspire

[↑ Parent](../README.md)

## Purpose
.NET Aspire hosting for local development. It holds only the app host.

## Contents
- [AppHost/](AppHost/README.md) — runs Postgres, the OCR service and the API locally.

## Public API
`dotnet run --project src/aspire/AppHost` (see [AppHost/](AppHost/README.md)).

## Dependencies and flows
The app host references [../ExpenseExplorer.Api](../ExpenseExplorer.Api/README.md) and the repository's
`ocr` folder; nothing references it.

## Decisions, invariants, pitfalls
Local use only; deployment uses Docker Compose. See [AppHost/](AppHost/README.md).
