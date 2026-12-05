# ExpenseExplorer.Application

[↑ Parent](../README.md)

## Purpose
The application layer: use cases that orchestrate the domain, and the ports (interfaces) that storage
must implement. It knows nothing about HTTP, EF Core or the UI.

## Contents
- `ExpenseExplorer.Application.csproj` — project file; references Domain and Contracts.
- [Budget/](Budget/README.md) — budget use cases, `IBudgetStore` and `IBudgetQueries`.
- [Dictionaries/](Dictionaries/README.md) — name queries, renaming with aliases and import hints.
- [ReceiptItems/](ReceiptItems/README.md) — `IReceiptItemQueries` for the cross-receipt line list.
- [Receipts/](Receipts/README.md) — receipt use cases, `IReceiptRepository`, `IReceiptQueries`, responses and CSV.
- [Reports/](Reports/README.md) — `IReportQueries`.
- [Users/](Users/README.md) — sessions, account administration, `IUserAccounts` and `IRefreshTokens`.

## Public API
- Static use-case classes: `ReceiptUseCases`, `BudgetUseCases`, `DictionaryUseCases`, `SessionUseCases`,
  `UserAdministration`. The ports are passed to each method as arguments:

```csharp
Result<ReceiptItem> item = await ReceiptUseCases.AddItemAsync(repository, command, cancellationToken);
```

- Write-side ports: `IReceiptRepository`, `IBudgetStore`, `IDictionaryEditor`, `IUserAccounts`, `IRefreshTokens`.
- Read-side ports: `IReceiptQueries`, `IReceiptItemQueries`, `IReportQueries`, `IBudgetQueries`,
  `IDictionaryQueries`, `INameHistory`.
- Helpers: `ReceiptResponses`, `ReceiptCsv`, `ImportHints`, `NameAliases`.

## Dependencies and flows
Depends on [../ExpenseExplorer.Domain](../ExpenseExplorer.Domain/README.md) and
[../ExpenseExplorer.Contracts](../ExpenseExplorer.Contracts/README.md).
[../ExpenseExplorer.Infrastructure](../ExpenseExplorer.Infrastructure/README.md) implements every port;
[../ExpenseExplorer.Api](../ExpenseExplorer.Api/README.md) parses requests into commands, calls the use cases
with the ports from dependency injection and turns the `Result` into an HTTP response.

## Decisions, invariants, pitfalls
- CQRS-lite rule: the read side returns the API contracts (Contracts DTOs) straight from storage, bypassing
  the domain; the write side uses only domain types, and commands made of domain types are valid by construction.
- Use cases save only when the domain operation succeeded.
- Use cases are static classes with the ports as arguments rather than services registered in DI; the reason
  is Not documented.
