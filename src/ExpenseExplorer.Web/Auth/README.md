# Auth

[↑ Parent](../README.md)

## Purpose
The browser side of the session: signing in and out, keeping the access token, refreshing it, and adding it
to API calls.

## Contents
- `AuthSession.cs` — the signed-in user and the access token; sign-in, restore, refresh, sign-out; `CanEdit` and `CanViewLogs`.
- `BearerTokenHandler.cs` — `DelegatingHandler` that adds the bearer token and retries once after a 401.

## Public API
- `AuthSession`: `SignInAsync(userName, password)` → `ApiProblem?`, `RestoreAsync()`, `AccessTokenAsync()`,
  `RefreshAsync(staleToken)`, `SignOutAsync()`, `User`, `IsSignedIn`, `IsRestored`, `CanEdit`, `CanViewLogs`,
  event `Changed`.
- `BearerTokenHandler(session, navigation)` — wraps the `HttpClient` of `ExpenseApi`.

## Dependencies and flows
Calls `/api/v1/auth/login`, `/refresh` and `/logout` with its own `HttpClient` (no token) and reads
[../../ExpenseExplorer.Contracts/Auth](../../ExpenseExplorer.Contracts/Auth/README.md). `MainLayout` calls
`RestoreAsync` once at start-up and sends a signed-out user to the sign-in page; `BearerTokenHandler` asks
`AccessTokenAsync` for every API call.

## Decisions, invariants, pitfalls
- The access token lives only in memory; the refresh token is an HttpOnly cookie, so a page reload restores
  the session through `/auth/refresh`.
- The token is refreshed when less than 30 seconds of it are left.
- Refreshes run one at a time, and a refresh is skipped when another caller already replaced the stale
  token: the API ends every session when a refresh token is used twice.
- After a 401 the handler refreshes once and retries; if that fails the user is sent to the sign-in page with
  the current address as the return path. Requests with a streamed or multipart body (file uploads) cannot be
  repeated, so a 401 on an upload also leads to the sign-in page.
