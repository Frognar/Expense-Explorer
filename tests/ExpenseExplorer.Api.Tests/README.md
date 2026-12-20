# ExpenseExplorer.Api.Tests

[↑ Parent](../README.md)

## Purpose
Integration tests of the HTTP API: each test talks to the real `ExpenseExplorer.Api` application hosted
in memory (`WebApplicationFactory<Program>`) on top of a real PostgreSQL started in a Docker container
(Testcontainers). Through the API they also cover the application and persistence layers. A few tests
call code directly without HTTP: the API's internal import parsers and log reading, and `ImportHints` of
the application layer. Tests of the
domain model alone belong in [ExpenseExplorer.Domain.Tests](../ExpenseExplorer.Domain.Tests/README.md).

## Contents
- `ExpenseExplorer.Api.Tests.csproj` — references `src/ExpenseExplorer.Api`, `Microsoft.AspNetCore.Mvc.Testing`
  and `Testcontainers.PostgreSql`; copies `Import\*.json` and `Import\*.eml` to the output directory.
- `ApiFixture.cs` — the assembly-wide fixture (one PostgreSQL container, signed-in clients per role), the
  `ApiFactory` that configures a test instance of the API, and the `WithAccessToken` client extension.
- `Http.cs` — `HttpClient` extensions `Get`/`Post`/`Put`/`Patch`/`Delete` with relative URLs and the test's
  cancellation token, `Read<T>()` for JSON bodies and `ErrorCodes()` for the `errorCodes` of a ProblemDetails response.
- `Seed.cs` — `UniqueStore(prefix)` and `ReceiptAsync(...)`, which creates a receipt with lines through the API.
- `AuthTests.cs` — sign-in, refresh cookie (`ee_refresh`, `HttpOnly`, `SameSite=Strict`, `Secure` behind an
  HTTPS proxy), refresh token rotation and reuse, sign-out, lockout after five wrong passwords, sign-in
  throttling, role checks, and the `users` command line.
- `ReceiptApiTests.cs` — creating, reading, changing, duplicating, deleting and listing receipts and their
  lines, with validation errors.
- `ReceiptItemApiTests.cs` — the receipt line browser: filters, sorting, paging, totals, reversed ranges.
- `DictionaryApiTests.cs` — renaming and merging stores, items and categories, and how renames feed imports.
- `SearchApiTests.cs` — suggestions and filters that ignore Polish diacritics and tolerate typos.
- `ReportApiTests.cs` — category and monthly reports, their default and maximum periods.
- `ExportApiTests.cs` — CSV export of a receipt.
- `BudgetApiTests.cs` — budget template, periods, funds, planned expenses, history, editor-only access;
  also defines the `ResponseChain.Then<T>()` helper.
- `ImportApiTests.cs` — JSON import: a Biedronka e-receipt (store recognised by the tax number, discounts,
  voucher split, bottle deposit paid and returned, local purchase date), a file naming its store, categories and
  descriptions, file errors including a missing store, refusal for a reader.
- `AllegroImportApiTests.cs` — Allegro e-mail import: quantities, delivery line, coupon as discount, several
  sellers, date fallback, refusal of e-mails without an order.
- `PhotoImportApiTests.cs` — photo import from what Claude read (Auchan receipt with categories and a discount,
  a date after today, unreadable lines, a missing store, no lines) and how a reading is written as JSON; also
  defines `UploadedPhotoReading`.
- `ImportHintsTests.cs` — unit tests of `ImportHints.Apply` (renamed names and known categories).
- `LegacyDatabaseTests.cs` — the first start on a database created by the previous version copies its data
  and keeps the old tables.
- `LogApiTests.cs` — the admin-only log panel: reading, filtering and paging log files, reading back lines
  written by the configured log formatter, log level of frontend file requests, day from the file name.
- `PipelineTests.cs` — health endpoint, ProblemDetails for unknown API routes and malformed JSON.
- [Import/](Import/README.md) — sample documents for the import tests.

## Public API
Nothing is used outside this project. Inside it, tests build on:

- `ApiFixture` (constructor-injected; registered with `[assembly: AssemblyFixture(...)]`):
  `Today` (2026-09-29), `App` (the shared `ApiFactory`), clients `Editor`, `Reader`, `Admin`, `Anonymous`,
  and `CreateDatabaseAsync(name)` that creates an empty database in the container and returns its connection string.
- `ApiFactory(connectionString, signInAttemptsPerMinute = 1000)`: `TestPassword`, `LogsDirectory`,
  `RunUsersAsync(password, args...)` (runs `users ...` of the command line, returns exit code and output),
  `SignInAsync(role)` (creates the `reader`/`editor`/`admin` user if needed and returns an access token).
- `Http`, `Seed`, `ClientExtensions.WithAccessToken`, `ResponseChain.Then<T>`.

```csharp
public class ExampleTests(ApiFixture api)
{
    [Fact]
    public async Task Example()
    {
        string store = Seed.UniqueStore("Example");
        ReceiptResponse receipt = await api.Editor.ReceiptAsync(store, ApiFixture.Today);
        HttpResponseMessage response = await api.Reader.Get($"/api/v1/receipts/{receipt.Id}");
    }
}
```

A test that needs its own database:

```csharp
await using ApiFactory app = new(await api.CreateDatabaseAsync($"my_{Guid.NewGuid():N}"));
HttpClient editor = app.CreateClient().WithAccessToken(await app.SignInAsync(UserRole.Editor));
```

## Dependencies and flows
- Depends on `src/ExpenseExplorer.Api` (and through it on Application, Contracts, Domain, Infrastructure).
  `ExpenseExplorer.Api` and `ExpenseExplorer.Infrastructure` declare `InternalsVisibleTo` for this project,
  so tests can use internal types such as `IReceiptPhotoReader`, `PhotoReading` and the import parsers.
- Needs Docker: `ApiFixture.InitializeAsync` starts a `postgres:16` container once per test run, creates the
  `api_tests` database, starts the shared `ApiFactory` and signs in one user per role.
- `ApiFactory.ConfigureWebHost` sets `ConnectionStrings:expense-explorer`, `Auth:SigningKeyPath` (a temporary
  key file), `Logs:Directory` (a temporary directory) and `Auth:SignInAttemptsPerMinute`, and replaces two
  services: `TimeProvider` with a fixed clock (noon UTC of `ApiFixture.Today`, local time zone UTC) and
  `IReceiptPhotoReader` with `UploadedPhotoReading`, which treats the uploaded file as what Claude read
  (`PhotoReading` as JSON). The Claude API is never called.
- On dispose, `ApiFactory` deletes its signing key file and log directory.

## Decisions, invariants, pitfalls
- Most test classes share the one `api_tests` database. Tests isolate their data by unique names
  (`Seed.UniqueStore`) instead of cleaning up; assertions over lists must filter to the test's own data.
- Tests whose data is global to the application get their own database through `CreateDatabaseAsync`:
  `BudgetApiTests` (one per test, because the template, groups and categories are shared by the whole app),
  `LegacyDatabaseTests`, and the sign-in throttling test (`signInAttemptsPerMinute: 2`). Database names
  must be unique within the run.
- The shared `ApiFactory` allows 1000 sign-ins per minute so that tests are not throttled.
- "Today" is fixed at 2026-09-29 (`ApiFixture.Today`); tests about future dates and default periods depend on it.
  It has the same value as `Given.Today` in the domain tests; whether the two must stay equal is Not documented.
- The PostgreSQL image is `postgres:16`, the same as in `docker-compose.yaml`; the version is changed
  together with the production one (owner's answer).
- Test names use underscores and test classes are public; `.editorconfig` turns off CA1707, CA1515 and
  CA2100 (SQL built from test constants) for `tests/**.cs`.
- Why application-layer behaviour is tested here rather than in a separate project: Not documented.
