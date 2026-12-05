# Http

[↑ Parent](../README.md)

## Purpose
Shared helpers that turn raw request values into `Result`s and `Result`s into HTTP responses. Endpoint
definitions live in the feature folders.

## Contents
- `ErrorResults.cs` — turns a list of `Error`s into ProblemDetails with an `errorCodes` extension.
- `Input.cs` — small parsers for raw values (`Required`, `Optional`, `InRange`, `OrderedRange`, `NonBlankDistinct`, `NonBlank`) and `TimeProvider.Today()`.
- `ResultHttpExtensions.cs` — `ToHttpAsync` and `ToHttp`: run a handler only for valid input and shape the response.

## Public API
All `internal`.
- `ErrorResults.From(errors)` — status by `ErrorType`, checked in this order: any `Unauthorized` → 401,
  any `NotFound` → 404, any `Conflict` → 409, otherwise 400 `ValidationProblem` with messages grouped by
  `Target`. Every response carries `errorCodes`: target → codes.
- `Input` error codes: `Input.Required`, `Input.OutOfRange`, `Input.RangeReversed`.
- `clock.Today()` — today's date in the server's local time zone.

```csharp
ReceiptRequestParser.ParseCreate(request, clock.Today())
    .ToHttpAsync(command => ReceiptUseCases.CreateAsync(receipts, command, ct), Created);
```

## Dependencies and flows
Depends on `Result`/`Error` from [../../ExpenseExplorer.Domain/Common](../../ExpenseExplorer.Domain/Common/README.md).
Used by every endpoint folder of the API: a parser builds `Result<command>`, `ToHttpAsync` calls the use
case, and both input and use-case errors end up in `ErrorResults.From`.

## Decisions, invariants, pitfalls
- `errorCodes` lets clients localize messages; the frontend reads it.
- An error with no `Target` is grouped under the empty key `""`.
- "Today" comes from the server's local time zone; the Docker Compose file sets `TZ=Europe/Warsaw` for that.
