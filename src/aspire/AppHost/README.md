# AppHost

[↑ Parent](../README.md)

## Purpose
The .NET Aspire app host for running the whole application locally: PostgreSQL and the API.
It is not used in deployment (Docker Compose is).

## Contents
- `AppHost.csproj` — Aspire AppHost SDK project; references the API project; `Aspire.Hosting.PostgreSQL`; suppresses warning `ASPIRE010`.
- `Program.cs` — declares the Postgres server and database and the API.
- `appsettings.json` — logging levels (`Aspire.Hosting.Dcp` at Warning).
- `appsettings.Development.json` — logging levels for Development.

The `Properties` folder (excluded from the README tree) holds `launchSettings.json` with the `https` and
`http` launch profiles.

## Public API
```sh
dotnet run --project src/aspire/AppHost
```
Resources: `postgres` with database `expense-explorer`, project `expense-explorer-api`. To import receipt
photos, set `ANTHROPIC_API_KEY` in the environment before starting; the app host passes it to the API.

## Dependencies and flows
Starts Postgres (persistent container with a data volume) and
[../../ExpenseExplorer.Api](../../ExpenseExplorer.Api/README.md) with a reference to the database (the
connection string `expense-explorer`), waiting for it, and with `ANTHROPIC_API_KEY` taken from the app host's
environment. The API endpoints are external.

## Decisions, invariants, pitfalls
- The Postgres container outlives the app host and keeps its data in a volume between runs.
- The database resource name `expense-explorer` must match `InfrastructureSetup.ConnectionStringName`.
- Why `ASPIRE010` is suppressed: Not documented.
