# Users

[↑ Parent](../README.md)

## Purpose
Accounts and refresh tokens on ASP.NET Core Identity and EF Core: the implementations of `IUserAccounts`
and `IRefreshTokens`, and the Identity entity types.

## Contents
- `UserAccount.cs` — the stored account (`IdentityUser<Guid>`); Identity handles password hashing and lockout.
- `IdentityRoles.cs` — the three Identity roles mirroring `UserRole`, with fixed ids, seeded by a migration.
- `IdentityUserAccounts.cs` — `IUserAccounts` on `UserManager<UserAccount>`.
- `RefreshTokenRow.cs` — stored refresh token: SHA-256 hash, created, expires, revoked.
- `RefreshTokenStore.cs` — `IRefreshTokens`: issue, redeem once, revoke, revoke all.

## Public API
`internal` classes registered by `AddInfrastructure`: `IdentityUserAccounts` as `IUserAccounts`,
`RefreshTokenStore` as `IRefreshTokens`. `IdentityRoles.All`, `NameOf`, `FromNames`.

## Dependencies and flows
Implements [../../ExpenseExplorer.Application/Users](../../ExpenseExplorer.Application/Users/README.md);
uses [../Persistence](../Persistence/README.md) (tables `users`, `roles`, `user_roles`, `refresh_tokens`).
Identity options are set in `InfrastructureSetup` (see [../README.md](../README.md)).

## Decisions, invariants, pitfalls
- Only the SHA-256 hash of a refresh token is stored, so a copy of the database cannot be used to sign in.
  Tokens are 32 random bytes, Base64url.
- Redeeming a token revokes it; redeeming an already revoked token revokes all the user's tokens; an
  expired token gives nothing. Issuing a token deletes the user's expired ones.
- A locked-out account is not verified even with the right password; a wrong password counts a failure, a
  right one resets the count. Lockout is 5 failures for 5 minutes (sensible defaults that may be changed).
- Roles are created by a migration, not at runtime. If an account has several roles (only possible outside
  the app), the highest wins; an account without a role is treated as `Reader`.
- Identity errors become `Identity.<code>` validation errors.
