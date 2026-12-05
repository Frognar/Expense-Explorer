# Layout

[↑ Parent](../README.md)

## Purpose
The page frames: the main layout with the app bar, navigation and user menu, and the bare layout of the
sign-in page.

## Contents
- `MainLayout.razor` — app bar, user menu (Dictionaries, Logs for admins, language, theme, sign out), bottom navigation on phones; restores the session and redirects signed-out users to sign-in.
- `NavLinks.razor` — the navigation destinations: Receipts, Items, Budget (editors only), Reports.
- `LoginLayout.razor` — a narrow centred container for the sign-in page.

## Public API
- `MainLayout` — the default layout of every routed page (`App.razor`).
- `NavLinks` parameters: `Horizontal`, `CanEdit`.

## Dependencies and flows
Uses [../Auth](../Auth/README.md) (`AuthSession`), [../Localization](../Localization/README.md),
[../Theming](../Theming/README.md) and `Routes`. On start `MainLayout` calls `AuthSession.RestoreAsync`;
until a user is signed in it shows a progress bar instead of the page.

## Decisions, invariants, pitfalls
- Every page behind `MainLayout` needs a signed-in user; without one the sign-in page takes over, with the
  current address as the return path.
- The same destinations appear on every screen size: in the app bar on desktop, in a bottom bar on phones.
- The budget link is shown only to editors, like everything that changes data; the API enforces the same.
- `CanEdit` is passed to `NavLinks` as a parameter so the links render again once the session is restored.
- The user menu shows "read-only access" next to the name of a user who cannot edit.
