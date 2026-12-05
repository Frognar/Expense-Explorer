# Auth

[↑ Parent](../README.md)

## Purpose
Authentication and authorization of the API: sign-in endpoints, JWT access tokens, the refresh cookie,
the signing key, the role policies, the sign-in rate limit, and the `users` command line for managing
accounts.

## Contents
- `AuthEndpoints.cs` — `/auth/login`, `/auth/refresh`, `/auth/logout`, `/auth/me`, and `SessionIssuer` (access token in the body, refresh token in the cookie).
- `AccessTokens.cs` — creates and validates HS256 JWTs with claims `sub`, `name`, `role`.
- `RefreshCookie.cs` — reads, writes and deletes the `ee_refresh` cookie.
- `SigningKey.cs` — loads the 64-byte signing key from a file or creates it on first start.
- `AuthOptions.cs` — the `Auth` section of appsettings.
- `AuthSetup.cs` — registers options, key, JWT bearer authentication, policies and the sign-in rate limiter.
- `Policies.cs` — `CanRead`, `CanEdit`, `CanViewLogs` and the roles each allows.
- `UserCommandLine.cs` — `users list|add|password|role|remove`, with passwords read at a prompt.

## Public API
Endpoints (under `/api/v1/auth`):
- `POST /login` (`LoginRequest` → `SessionResponse`), rate-limited per client address.
- `POST /refresh` — trades the refresh cookie for a new session; on failure deletes the cookie.
- `POST /logout` — revokes the refresh token, deletes the cookie, 204.
- `GET /me` (`CanRead`) → `CurrentUserResponse`.

Policies: `CanRead` = Reader, Editor, Admin; `CanEdit` = Editor, Admin; `CanViewLogs` = Admin.

Configuration (`Auth` section): `Issuer`, `Audience` (both default `expense-explorer`),
`AccessTokenLifetime` (15 min), `RefreshTokenLifetime` (30 days), `SigningKeyPath`
(`keys/jwt-signing.key`), `SignInAttemptsPerMinute` (10).

Command line:
```sh
dotnet ExpenseExplorer.Api.dll users add jan editor      # asks for the password
dotnet ExpenseExplorer.Api.dll users role jan admin
```
Commands: `users list`, `users add <name> <reader|editor|admin>`, `users password <name>` (signs the user
out everywhere), `users role <name> <reader|editor|admin>`, `users remove <name>`. Exit code 0 on success,
1 on errors, 2 with the usage text.

## Dependencies and flows
Uses [../../ExpenseExplorer.Application/Users](../../ExpenseExplorer.Application/Users/README.md)
(`SessionUseCases`, `UserAdministration`, `IUserAccounts`, `IRefreshTokens`),
[../../ExpenseExplorer.Domain/Users](../../ExpenseExplorer.Domain/Users/README.md) and
[../../ExpenseExplorer.Contracts/Auth](../../ExpenseExplorer.Contracts/Auth/README.md).
Sign-in: credentials → `SessionUseCases.SignInAsync` → `SessionIssuer` writes the JWT in the body and the
refresh token in the cookie. `Program.cs` runs `UserCommandLine` instead of the web server when the first
argument is `users`, after migrating the database.

## Decisions, invariants, pitfalls
- The refresh token lives in an HttpOnly, `SameSite=Strict` cookie with path `/api/v1/auth`, so page scripts
  cannot read it and other requests do not carry it. It is `Secure` only when the request came over HTTPS,
  because the app may also be served over plain HTTP on a home network.
- The signing key is generated once and kept in a file (owner read/write only on Unix), so tokens survive
  restarts and nobody has to invent a key. A key file of the wrong length throws `InvalidOperationException` when the key is
  loaded; delete the file to generate a new one (all access tokens become invalid).
- Token lifetime is checked against the app's `TimeProvider`, the same clock that issued it; only HS256 is accepted.
- The rate limit (10 sign-ins per minute per client address, then 429) relies on forwarded headers from the
  reverse proxy for the client address (see [../README.md](../README.md)). The limit is a sensible default
  and may be changed.
- Passwords are typed at a prompt, never passed as arguments, so they stay out of shell history.
- `/me` answers from the token's claims; a role change shows up at the next refresh, which reads the user again.
- The owner is considering dropping sign-in altogether, as the app runs only on the local network
  (backlog issue); this README describes the current roles.
