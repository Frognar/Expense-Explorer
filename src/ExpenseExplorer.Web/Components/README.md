# Components

[↑ Parent](../README.md)

## Purpose
Reusable Razor components: form inputs, list helpers and the three report views. Whole pages are in
[../Pages](../Pages/README.md), dialogs in [../Dialogs](../Dialogs/README.md).

## Contents
- `BudgetHistory.razor` — the budget tab of the reports: spending against plan per group for the last periods.
- `CategoryReport.razor` — spending per category for a date range, as bars relative to the largest category.
- `MonthlyReport.razor` — spending per month, one bar per month, with the average of full months.
- `ChipsFilter.razor` — picks any number of stores, items or categories as chips, with suggestions.
- `DateInput.razor` — MudBlazor date picker in the app's language; tapping the field opens the calendar.
- `DecimalInput.razor` — number field that accepts both `3,60` and `3.60`.
- `FilterPanel.razor` — foldable filter panel with apply and clear, showing the number of active filters.
- `Pager.razor` — page navigation from `Page`, `PageSize`, `TotalCount`.
- `PeriodList.razor` — earlier budget periods, newest first, for when none covers today.
- `ProblemAlert.razor` — shows the errors of an `ApiProblem` that belong to none of the form's fields.
- `RangeInput.razor` — two optional bounds, both included.
- `ReceiptLine.razor` — one receipt line: item and category on the left, cost on the right.
- `SortPicker.razor` — generic sort field and direction picker.
- `SuggestField.razor` — free text with suggestions from earlier entries (stores, items, categories).

## Public API
Components used as tags, for example:

```razor
<SuggestField Kind="Suggestions.Stores" @bind-Value="_store" Label="@Language.Text.Store"/>
<Pager Page="_list.Receipts.Page" PageSize="_list.Receipts.PageSize" TotalCount="_list.Receipts.TotalCount" PageChanged="..."/>
```

## Dependencies and flows
Use `ExpenseApi` ([../Api](../Api/README.md)) for suggestions and report data, `Language`
([../Localization](../Localization/README.md)) for texts, and `Display` for formatting.
The report components are shown by the Reports page; the inputs by pages and dialogs.

## Decisions, invariants, pitfalls
- Dates use MudBlazor's picker rather than the browser's, because the browser shows dates in its own
  language, not the app's.
- `DecimalInput` keeps the text as typed; only a value changed from outside replaces it.
- `MonthlyReport` leaves the current month out of the average, as it has only just begun, and draws it paler.
- `CategoryReport` without dates lets the API choose the current month and shows the dates it used.
