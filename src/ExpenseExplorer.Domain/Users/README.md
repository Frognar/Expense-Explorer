# Users

[↑ Parent](../README.md)

## Purpose
Validated values describing an application account: its login, a new password and its role.
Storage of accounts, password hashing and sign-in live in Infrastructure and Application, not here.

## Contents
- `UserName.cs` — login of an account: 3 to 50 ASCII letters, digits, `.`, `-` or `_`, trimmed.
- `Password.cs` — a new password; length 10 to 128 is the only rule; `ToString()` returns `***`.
- `UserRole.cs` — `Reader`, `Editor`, `Admin`; each role can do everything the ones before it can.

## Public API
- `UserName.Create(string?)` → `Result<UserName>`; error codes `UserName.Empty`, `UserName.Length`,
  `UserName.InvalidCharacters`.
- `Password.Create(string?)` → `Result<Password>`; error codes `Password.TooShort`, `Password.TooLong`.
  Constants `Password.MinLength = 10`, `Password.MaxLength = 128`.
- `UserRole` enum, ordered `Reader < Editor < Admin`.

## Dependencies and flows
Depends on [../Common](../Common/README.md). Used by
[../../ExpenseExplorer.Application/Users](../../ExpenseExplorer.Application/Users/README.md) (commands and
the `IUserAccounts` port), by the `users` command line and the authorization policies in
[../../ExpenseExplorer.Api/Auth](../../ExpenseExplorer.Api/Auth/README.md).

## Decisions, invariants, pitfalls
- Passwords are checked only for length: the code comment says long passphrases are easier to remember
  and harder to guess than short passwords with forced symbols.
- `Password.ToString()` hides the value so it does not end up in logs or debugger views.
- Every account has exactly one role. The API checks roles by name (`Policies.cs` lists `Reader`,
  `Editor`, `Admin`), so renaming an enum member breaks stored roles and policies.
- The comment on `UserRole.Reader` says a reader "can browse everything"; in the API a reader cannot
  open the budget or the logs (see [../../ExpenseExplorer.Api](../../ExpenseExplorer.Api/README.md)).
