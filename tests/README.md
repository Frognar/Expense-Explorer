# tests

[↑ Parent](../README.md)

## Purpose
All automated tests of the .NET solution. Two test projects: integration tests of the HTTP API over a
real PostgreSQL, and unit tests of the domain model. Production code lives in `src/`; the Blazor
frontend (`ExpenseExplorer.Web`) and the OCR service (`ocr/`) have no tests here.

## Contents
- `Directory.Build.props` — shared settings of the test projects: imports the root
  `Directory.Build.props`, marks projects as not packable, `OutputType` `Exe`, no XML documentation file,
  the `xunit.v3.mtp-v2` package and a global `using Xunit`.
- [ExpenseExplorer.Api.Tests/](ExpenseExplorer.Api.Tests/README.md) — integration tests of the API, run in
  memory against PostgreSQL in a Docker container; also cover the application and persistence layers and the import parsers.
- [ExpenseExplorer.Domain.Tests/](ExpenseExplorer.Domain.Tests/README.md) — unit tests of the domain:
  value objects, `Receipt`, line prices, `Result`, budget periods and summaries.

## Public API
None; the projects are not referenced by other code. Both are listed in `ExpenseExplorer.slnx` under
`/tests/` and run with the project's test command:

```sh
dotnet test --solution ExpenseExplorer.slnx
```

`global.json` selects `Microsoft.Testing.Platform` as the test runner. The API tests need Docker running.

## Dependencies and flows
- `ExpenseExplorer.Api.Tests` references `src/ExpenseExplorer.Api` and uses `Microsoft.AspNetCore.Mvc.Testing`
  and `Testcontainers.PostgreSql` (`postgres:16`); it replaces the clock and the OCR client with test doubles.
  Details in [ExpenseExplorer.Api.Tests](ExpenseExplorer.Api.Tests/README.md).
- `ExpenseExplorer.Domain.Tests` references only `src/ExpenseExplorer.Domain`.
- Package versions come from the root `Directory.Packages.props`; analyzer and build settings from the root
  `Directory.Build.props` (all analyzers on, warnings as errors).

## Decisions, invariants, pitfalls
- Tests run on Microsoft Testing Platform (`xunit.v3.mtp-v2`, `OutputType` `Exe`, runner set in
  `global.json`) because it is the new standard in .NET 10 (owner's answer).
- Both projects fix "today" at 2026-09-29 (`ApiFixture.Today`, `Given.Today`); whether the two values must
  stay equal is Not documented.
- The PostgreSQL version in the tests is changed together with the production one (owner's answer).
- `.editorconfig` relaxes CA1707, CA1515 and CA2100 for `tests/**.cs` (underscored test names, public test
  classes required by xUnit, SQL built from test constants).
- Why there are only these two test projects (application layer tested through the API, frontend without
  tests): Not documented.
