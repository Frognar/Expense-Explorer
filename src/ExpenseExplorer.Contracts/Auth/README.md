# Auth

[↑ Parent](../README.md)

## Purpose
Request and response bodies of the sign-in endpoints under `/api/v1/auth`. Token handling itself lives in
the API, not here.

## Contents
- `AuthContracts.cs` — `LoginRequest`, `SessionResponse` and `CurrentUserResponse`.

## Public API
- `LoginRequest(string? UserName, string? Password)` — body of `POST /api/v1/auth/login`.
- `SessionResponse(string AccessToken, DateTimeOffset ExpiresAt, CurrentUserResponse User)` — answer of
  `login` and `refresh`. The access token goes in the `Authorization: Bearer` header of API calls.
- `CurrentUserResponse(string UserName, string Role, bool CanEdit, bool CanViewLogs)` — also the answer of
  `GET /api/v1/auth/me`. `Role` is `Reader`, `Editor` or `Admin`; `CanEdit` is true for editors and admins,
  `CanViewLogs` only for admins.

## Dependencies and flows
No dependencies. Produced by [../../ExpenseExplorer.Api/Auth](../../ExpenseExplorer.Api/Auth/README.md) and
read by the frontend's `AuthSession` and `ExpenseApi` in
[../../ExpenseExplorer.Web](../../ExpenseExplorer.Web/README.md).

## Decisions, invariants, pitfalls
- The refresh token is never in a body: it travels in an HttpOnly cookie that scripts cannot read.
- The frontend decides what to show from `CanEdit` and `CanViewLogs`; the API enforces the same rules
  with its own policies.
