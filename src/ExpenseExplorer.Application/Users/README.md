# Users

[↑ Parent](../README.md)

## Purpose
Signing in, refreshing and ending sessions, and account administration, written against two ports:
stored accounts and refresh tokens. Access tokens (JWT) and cookies belong to the API, not here.

## Contents
- `SessionUseCases.cs` — `SignInAsync`, `RefreshAsync`, `SignOutAsync`.
- `UserAdministration.cs` — create, change password, change role, remove; run from the command line.
- `UserCommands.cs` — `Credentials`, `Session`, `SessionClock`, `CreateUser`, `ChangePassword`, `ChangeRole`, `RemoveUser`.
- `IUserAccounts.cs` — port for stored accounts; passwords are only verified, never returned.
- `IRefreshTokens.cs` — port for one-time refresh tokens, and the `RefreshToken` record.
- `AuthenticatedUser.cs` — id, user name and role of a verified account.
- `UserErrors.cs` — `Auth.InvalidCredentials`, `Auth.SessionExpired` (Unauthorized), `User.NameTaken` (Conflict), `User.NotFound` (NotFound).

## Public API
- `SessionUseCases.SignInAsync(accounts, refreshTokens, credentials, clock, ct)` → `Result<Session>`.
- `SessionUseCases.RefreshAsync(accounts, refreshTokens, refreshToken, clock, ct)` → `Result<Session>`.
- `SessionUseCases.SignOutAsync(refreshTokens, refreshToken, now, ct)`.
- `UserAdministration.CreateAsync`, `ChangePasswordAsync`, `ChangeRoleAsync`, `RemoveAsync` → `Result<AuthenticatedUser>`.
- `IUserAccounts` — `VerifyAsync`, `FindAsync`, `ListAsync`, `CreateAsync`, `ChangePasswordAsync`,
  `ChangeRoleAsync`, `RemoveAsync`.
- `IRefreshTokens` — `IssueAsync`, `RedeemAsync`, `RevokeAsync`, `RevokeAllAsync`.

## Dependencies and flows
Depends on [../../ExpenseExplorer.Domain/Users](../../ExpenseExplorer.Domain/Users/README.md).
Called by the auth endpoints and the `users` command line in
[../../ExpenseExplorer.Api/Auth](../../ExpenseExplorer.Api/Auth/README.md); the ports are implemented with
ASP.NET Core Identity in [../../ExpenseExplorer.Infrastructure/Users](../../ExpenseExplorer.Infrastructure/Users/README.md).

## Decisions, invariants, pitfalls
- An unknown user, a wrong password and a locked account all give the same `Auth.InvalidCredentials`,
  so they cannot be told apart.
- Repeated failures lock the account for a while; a locked account is not verified even with the right password.
- Every refresh token can be used once. Using it again means it leaked, so all sessions of the user end.
- Refreshing reads the user again, so a changed role applies at once.
- A new password ends every session (all refresh tokens of the user are revoked).
