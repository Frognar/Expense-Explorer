# Localization

[↑ Parent](../README.md)

## Purpose
The interface language (Polish or English) and every text of the interface, including messages for the
API's error codes.

## Contents
- `Language.cs` — the chosen language, kept in the browser's `localStorage` (`language`); culture, texts and error messages.
- `UiText.cs` — `UiText` with a `required` property per text, and its `Polish` and `English` instances (including the `Errors` map of error codes).

## Public API
- `Language.Available` — `pl` (Polski), `en` (English); `Code` (default `pl`), `Text`, `Culture`
  (`pl-PL` or `en-GB`), `LoadAsync(js)`, `SaveAsync(js, code)`, `Error(code)`, `Errors(codes)`.
- `UiText.Polish`, `UiText.English`.

## Dependencies and flows
Uses enum types from [../../ExpenseExplorer.Contracts](../../ExpenseExplorer.Contracts/README.md) for labels.
`Program.cs` loads the language before the first render and sets the default culture, so dates and numbers
follow it. Every page, component and dialog reads its texts from `Language.Text`.

## Decisions, invariants, pitfalls
- A missing translation is a compile error (`required` properties), not a blank label.
- Switching the language saves it and reloads the app.
- An error code without a message falls back to a general "unexpected error" text; new API error codes
  need an entry in both `Errors` maps.
