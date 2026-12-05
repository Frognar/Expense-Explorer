# Common

[↑ Parent](../README.md)

## Purpose
The result and error types every layer uses to report a failed operation without exceptions, and the
shared parser for required text. Nothing domain-specific (receipts, budget, users) belongs here.

## Contents
- `Error.cs` — `ErrorType` (`Validation`, `NotFound`, `Conflict`, `Unauthorized`) and the `Error` record (`Code`, `Message`, `Type`, optional `Target`).
- `Result.cs` — `Result<T>` (a value or at least one error, never both) and the static `Result` factory.
- `ResultCombine.cs` — `Combine` for two to five independent results and `Sequence` for a list; both collect every error.
- `RequiredText.cs` — internal parser for trimmed, non-empty text with a maximum length.

## Public API
- `Error(string Code, string Message, ErrorType Type = ErrorType.Validation, string? Target = null)`.
  `Code` is stable and meant for clients; `Target` names the input the error refers to.
  `error.For("store")` returns a copy with `Target` set.
- `Result.Success(value)`, `Result.Failure<T>(error)`, `Result.Failure<T>(errors)`.
- `Result<T>`: `IsSuccess`, `Errors`, `Match(onSuccess, onFailure)`, `Map`, `Bind`,
  `ForTarget(target)` (sets `Target` on every error).
- `ResultCombine.Combine(r1, r2, …, (v1, v2, …) => …)` and `ResultCombine.Sequence(results)`.

```csharp
Result<Purchase> purchase = ResultCombine.Combine(
    ItemName.Create(request.Item).ForTarget("item"),
    CategoryName.Create(request.Category).ForTarget("category"),
    price,
    Description.CreateOptional(request.Description).ForTarget("description"),
    (item, category, linePrice, description) => new Purchase(item, category, linePrice, description));
```

- `RequiredText` is `internal`; it is used by the text value objects in [../Receipts](../Receipts/README.md)
  and [../Budget](../Budget/README.md). It produces the codes `<prefix>.Empty` and `<prefix>.TooLong`.

## Dependencies and flows
No dependencies beyond the .NET base library. Application, Infrastructure and Api build on these types: the domain
value objects return `Result<T>`, the application use cases pass them on, and the API turns the errors
of a failure into an HTTP response, choosing the status from `ErrorType`
(see [../../ExpenseExplorer.Api/Http](../../ExpenseExplorer.Api/Http/README.md)).

## Decisions, invariants, pitfalls
- A failed `Result<T>` always has at least one error; constructing one with none throws `ArgumentException`.
- `Bind` stops at the first failure; `Combine` and `Sequence` evaluate all inputs and return every error,
  so a form can show all invalid fields at once.
- `RequiredText` trims the value before checking it; the stored value is the trimmed one.
- Reason for avoiding exceptions in favour of `Result<T>`: Not documented.
