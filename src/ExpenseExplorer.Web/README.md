# ExpenseExplorer.Web

[↑ Parent](../README.md)

## Purpose
The Blazor WebAssembly frontend (MudBlazor, mobile first). It runs in the browser, talks to the API only
over HTTP using the Contracts types, and is served by the API.

## Contents
- `ExpenseExplorer.Web.csproj` — Blazor WebAssembly project; MudBlazor; references only Contracts; loads all globalization data.
- `Program.cs` — registers `AuthSession`, `ExpenseApi` with `BearerTokenHandler`, `Language`, `Appearance`, `BackNavigation`, MudBlazor; loads language and theme before start.
- `App.razor` — theme, dialog/snackbar/popover providers and the router with `MainLayout` as default layout.
- `_Imports.razor` — shared `@using` directives.
- `Routes.cs` — addresses of the app's pages in one place.
- `Display.cs` — formatting of money (always "zł"), whole money, compact numbers, months, quantities and dates in the current culture.
- `BackNavigation.cs` — the back arrow: browser back after in-app navigation, otherwise a given page.
- `NavigationExtensions.cs` — `IsOn(page)`: whether the current address is a page, ignoring the query.
- `ReportView.cs` — tabs of the reports page: `Categories`, `Months`, `Budget`.
- [Api/](Api/README.md) — typed API client, `ApiResult`, filters in the address.
- [Auth/](Auth/README.md) — `AuthSession` and `BearerTokenHandler`.
- [Components/](Components/README.md) — inputs, list helpers and report views.
- [Dialogs/](Dialogs/README.md) — create/change dialogs and confirmation.
- [Layout/](Layout/README.md) — main and sign-in layouts, navigation.
- [Localization/](Localization/README.md) — Polish/English texts and error messages.
- [Pages/](Pages/README.md) — routed pages.
- [Theming/](Theming/README.md) — light/dark choice and colours.

The `wwwroot` folder (excluded from the README tree) holds `index.html` (loading text, theme set before the
first paint), `css/app.css`, `js/files.js` (`downloadFile`), `js/keyboard.js` (Enter picks an open
suggestion instead of submitting the form), the icons and the web manifest.

## Public API
None to other projects: the API project references it only to serve its files. Inside the app, pages are
reached through `Routes` and data through `ExpenseApi`.

## Dependencies and flows
Depends only on [../ExpenseExplorer.Contracts](../ExpenseExplorer.Contracts/README.md). Served by
[../ExpenseExplorer.Api](../ExpenseExplorer.Api/README.md) (Blazor framework files, static files and the
`index.html` fallback for client routes).
Start: load language and theme → `MainLayout` restores the session from the refresh cookie → pages read the
filter from the address → `ExpenseApi` (token added by `BearerTokenHandler`) → `ApiResult` → render, errors
shown through `Language.Errors` and `errorCodes`.

## Decisions, invariants, pitfalls
- Amounts are always shown with "zł"; the app has no currency (see
  [../ExpenseExplorer.Domain/Receipts](../ExpenseExplorer.Domain/Receipts/README.md)).
- Default language Polish, default theme dark, both remembered in `localStorage`.
- What a user may do is decided from `CanEdit`/`CanViewLogs` of the session; the API enforces the same rules.
- The back arrow returns to where the user came from, keeping that list's filters and scroll position;
  `BackNavigation` is created at start so it sees every navigation.
