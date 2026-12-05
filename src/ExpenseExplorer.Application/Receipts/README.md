# Receipts

[↑ Parent](../README.md)

## Purpose
Use cases that change receipts, the ports to load/store receipts and to read them, and the conversion of
a receipt to a response and to CSV. Parsing HTTP input and import files is not here.

## Contents
- `ReceiptUseCases.cs` — static use cases: create, import, change, delete, duplicate, add/change/remove a line.
- `ReceiptCommands.cs` — commands made only of domain types (`CreateReceipt`, `ChangeReceipt`, `DeleteReceipt`, `DuplicateReceipt`, `AddReceiptItem`, `ChangeReceiptItem`, `RemoveReceiptItem`, `ImportReceipt`).
- `IReceiptRepository.cs` — write-side port: find, add, remove whole `Receipt` aggregates and save.
- `IReceiptQueries.cs` — read-side port (`GetAsync`, `ListAsync`) and the validated `ReceiptListQuery`.
- `ReceiptResponses.cs` — maps a domain `Receipt` or `ReceiptItem` to its Contracts response.
- `ReceiptCsv.cs` — writes a receipt as CSV and builds a safe file name.
- `ApplicationErrors.cs` — `Receipt.NotFound` (NotFound).

## Public API
- `ReceiptUseCases.CreateAsync`, `ImportAsync`, `ChangeAsync`, `DeleteAsync`, `DuplicateAsync`,
  `AddItemAsync`, `ChangeItemAsync`, `RemoveItemAsync` — each takes the ports and a command and returns
  `Result<Receipt>` or `Result<ReceiptItem>`.

```csharp
Result<Receipt> created = await ReceiptUseCases.CreateAsync(repository, new CreateReceipt(store, date), ct);
```

- `IReceiptRepository` — `FindAsync`, `Add`, `Remove`, `SaveChangesAsync`.
- `IReceiptQueries` — `GetAsync(id)` → `ReceiptResponse?`, `ListAsync(ReceiptListQuery)` → `ReceiptListResponse`.
- `ReceiptResponses.From(receipt | item)`.
- `ReceiptCsv.Write(ReceiptResponse)` and `ReceiptCsv.FileName(ReceiptResponse)` (`<store>-<yyyy-MM-dd>.csv`,
  every character that is not a letter or digit replaced by `-`).

## Dependencies and flows
Depends on [../../ExpenseExplorer.Domain/Receipts](../../ExpenseExplorer.Domain/Receipts/README.md),
[../../ExpenseExplorer.Contracts/Receipts](../../ExpenseExplorer.Contracts/Receipts/README.md) and
`ImportHints`/`INameHistory` from [../Dictionaries](../Dictionaries/README.md).
The API endpoints ([../../ExpenseExplorer.Api/Receipts](../../ExpenseExplorer.Api/Receipts/README.md)) parse a
request into a command and call a use case; the use case loads the receipt through `IReceiptRepository`,
calls the aggregate's method and saves. The ports are implemented in
[../../ExpenseExplorer.Infrastructure/Receipts](../../ExpenseExplorer.Infrastructure/Receipts/README.md).

## Decisions, invariants, pitfalls
- Each use case loads what it needs, lets the domain decide and saves only on success; a missing receipt
  gives `Receipt.NotFound`.
- Commands carry only domain types, so a command that exists is already valid.
- `ImportAsync` saves the receipt and all its lines together, or nothing; names and categories first go
  through `ImportHints` (aliases and last categories).
- The read side (`IReceiptQueries`) answers straight from storage, bypassing the domain model.
- CSV: the receipt row on top, a blank line, then one row per line; numbers use a dot as the decimal
  separator; text is quoted when it contains `,`, `"`, CR or LF; text starting with `=`, `+`, `-`, `@`,
  tab or CR gets a leading `'` so a spreadsheet never treats it as a formula.
