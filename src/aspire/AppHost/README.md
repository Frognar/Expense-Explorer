# AppHost

[↑ Parent](../README.md)

## Purpose
The .NET Aspire app host for running the whole application locally: PostgreSQL, the OCR service and the API.
It is not used in deployment (Docker Compose is).

## Contents
- `AppHost.csproj` — Aspire AppHost SDK project; references the API project; `Aspire.Hosting.PostgreSQL`; suppresses warning `ASPIRE010`.
- `Program.cs` — declares the Postgres server and database, the OCR container and the API.
- `appsettings.json` — logging levels (`Aspire.Hosting.Dcp` at Warning).
- `appsettings.Development.json` — logging levels for Development.

The `Properties` folder (excluded from the README tree) holds `launchSettings.json` with the `https` and
`http` launch profiles.

## Public API
```sh
dotnet run --project src/aspire/AppHost
```
Resources: `postgres` with database `expense-explorer`, container `ocr` built from the repository's `ocr`
folder, project `expense-explorer-api`.

## Dependencies and flows
Starts Postgres (persistent container with a data volume), builds the OCR image from `../../../ocr`
(the repository's `ocr` folder) with an HTTP endpoint on target port 8000, and starts
[../../ExpenseExplorer.Api](../../ExpenseExplorer.Api/README.md) with a reference to the database (the
connection string `expense-explorer`), waiting for it, and with `Ocr__Url` set to the OCR endpoint. The API
endpoints are external.

## Decisions, invariants, pitfalls
- The Postgres container outlives the app host and keeps its data in a volume between runs.
- The database resource name `expense-explorer` must match `InfrastructureSetup.ConnectionStringName`.
- Why `ASPIRE010` is suppressed: Not documented.
