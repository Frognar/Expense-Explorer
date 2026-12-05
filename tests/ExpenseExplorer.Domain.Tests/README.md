# ExpenseExplorer.Domain.Tests

[↑ Parent](../README.md)

## Purpose
Unit tests of `src/ExpenseExplorer.Domain`: value objects, the `Receipt` aggregate, line prices, the
`Result` type and the budget calculations. No database, no HTTP. Tests that go through the API belong in
[ExpenseExplorer.Api.Tests](../ExpenseExplorer.Api.Tests/README.md).

## Contents
- `ExpenseExplorer.Domain.Tests.csproj` — references `src/ExpenseExplorer.Domain` only.
- `Given.cs` — test data helpers: `Today` (2026-09-29), `Valid(result)`, `Money`, `Quantity`, `Date`,
  `Purchase(...)` with defaults, and `Receipt()` (an empty Biedronka receipt dated today).
- `ValueObjectTests.cs` — `StoreName` (blank, trimmed, too long), `Description` (blank means missing),
  `Money` and `Quantity` validation, `PurchaseDate` (today allowed, future rejected), non-empty identifiers.
- `LinePriceTests.cs` — line total is amount minus discount, unit price derived from amount and quantity,
  discount may equal but not exceed the amount.
- `ReceiptTests.cs` — `Receipt`: total, adding/changing/removing items with error cases, read-only items,
  `Duplicate` (new identifiers and date, independent of the original), `Restore` (order kept, duplicate
  identifiers rejected).
- `ResultTests.cs` — `Result`: `Combine` collects every error, failure without errors is not allowed,
  `Sequence` keeps order and collects errors.
- `BudgetTests.cs` — `BudgetPeriod` (month from pay day, days left, ordering and maximum length),
  `BudgetSummary.Calculate` (free pool, nothing per day after the period), fund amount rules.

## Public API
None outside this project. `Given` is the shared helper for building valid domain objects:

```csharp
Receipt receipt = Given.Receipt();
Purchase milk = Given.Purchase(item: "Milk", quantity: 2m, amount: 6.98m);
```

## Dependencies and flows
Depends only on `ExpenseExplorer.Domain`. Gets xUnit v3 on Microsoft Testing Platform from
the shared `Directory.Build.props` of [tests](../README.md).

## Decisions, invariants, pitfalls
- `Given.Today` is fixed at 2026-09-29 and is passed to `PurchaseDate.Create` as "today"; it has the same
  value as `ApiFixture.Today` in the API tests. Whether the two must stay equal is Not documented.
- `Given.Valid` throws when a `Result` is a failure, so a helper fed invalid data fails the test with the error codes.
- Test names use underscores; `.editorconfig` turns off CA1707 and CA1515 for `tests/**.cs`.
