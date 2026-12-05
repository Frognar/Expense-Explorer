# Theming

[↑ Parent](../README.md)

## Purpose
The light/dark choice and the colours of the app.

## Contents
- `Appearance.cs` — light or dark, kept in `localStorage` (`theme`); dark unless the user picked light.
- `Themes.cs` — the MudBlazor theme `Themes.App` with a dark and a light palette.

## Public API
- `Appearance.IsDark`, `LoadAsync(js)`, `SwitchAsync(js)`, event `Changed`.
- `Themes.App`.

## Dependencies and flows
`Program.cs` loads the appearance before start; `App.razor` passes `Themes.App` and `Appearance.IsDark` to
`MudThemeProvider` and re-renders on `Changed`; the user menu in [../Layout](../Layout/README.md) switches it.

## Decisions, invariants, pitfalls
- The dark palette follows the owner's desktop theme (deep green-black background, mint text, material
  accents).
- Switching also sets `data-theme` on the document; `wwwroot/index.html` reads the same `localStorage` key
  before Blazor starts, so the page never flashes white. Both must keep using the key `theme`.
