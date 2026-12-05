# ExpenseExplorer.Infrastructure

[↑ Parent](../README.md)

## Purpose
Everything that talks to PostgreSQL: the EF Core model and migrations, and the implementations of every
Application port (receipts, receipt lines, reports, dictionaries, budget, users and refresh tokens).
It contains no HTTP code.

## Contents
- `ExpenseExplorer.Infrastructure.csproj` — project file; EF Core, Npgsql, Identity EF stores; references Application; internals visible to `ExpenseExplorer.Api.Tests`.
- `InfrastructureSetup.cs` — `AddInfrastructure` (DI registrations, Identity options) and `MigrateDatabaseAsync`.
- [Budget/](Budget/README.md) — `IBudgetStore` and `IBudgetQueries`.
- [Dictionaries/](Dictionaries/README.md) — name queries, renaming with aliases, name history.
- [Persistence/](Persistence/README.md) — `DbContext`, rows, check constraints, text search, migrations.
- [ReceiptItems/](ReceiptItems/README.md) — the cross-receipt line list.
- [Receipts/](Receipts/README.md) — the receipt repository, mapping and read queries.
- [Reports/](Reports/README.md) — category and monthly reports.
- [Users/](Users/README.md) — Identity accounts, roles and refresh tokens.

## Public API
```csharp
builder.Services.AddInfrastructure(connectionString);   // connection string name: "expense-explorer"
await app.Services.MigrateDatabaseAsync();
```
- `InfrastructureSetup.ConnectionStringName = "expense-explorer"`.
- Everything else is `internal` and reached through the Application ports registered as scoped services.

## Dependencies and flows
Depends on [../ExpenseExplorer.Application](../ExpenseExplorer.Application/README.md) (and through it Domain and
Contracts), EF Core 10, Npgsql and ASP.NET Core Identity. Used by
[../ExpenseExplorer.Api](../ExpenseExplorer.Api/README.md), which calls `AddInfrastructure` and runs
`MigrateDatabaseAsync` at start-up, before handling requests or the `users` command line.
Receipts are written by mapping rows to the `Receipt` aggregate and back; the other stores write rows
from the Application commands. Read queries build Contracts responses from rows, mostly projected in SQL
(a single receipt is mapped through the domain first).

## Decisions, invariants, pitfalls
- GSS encryption is disabled on the connection: the code comment says the database is reached with a
  password on a private network, and without this Npgsql probes for Kerberos and the container prints a warning.
- Schema `expense`; migrations run automatically on start (see [Persistence/](Persistence/README.md)).
- Identity: passwords need only 10 characters (no forced character classes, matching `Password`), user
  names allow ASCII letters, digits, `.`, `-`, `_`; lockout after 5 failures for 5 minutes. These limits
  are sensible defaults and may be changed.
- Rows that break domain rules throw `InvalidDataException` when loaded rather than being hidden.
- Sorting for paged lists always ends with `Id` for stable paging.
- The database does not currently enforce `amount >= 0` for budget items, despite the model
  (see [Persistence/](Persistence/README.md)).
