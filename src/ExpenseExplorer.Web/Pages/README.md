# Pages

[↑ Parent](../README.md)

## Purpose
The routed pages of the frontend.

## Contents
- `Receipts.razor` — `/`: receipt list with filters, totals, paging; new receipt and imports (JSON, Allegro, photo) for editors.
- `Receipt.razor` — `/receipts/{id}`: one receipt with its lines; edit, duplicate, CSV export, delete, line add/edit/duplicate/remove for editors.
- `ReceiptItems.razor` — `/receipt-items`: every receipt line with filters, sorting, paging and total cost.
- `Reports.razor` — `/reports`: tabs for categories, months and (editors only) budget history.
- `Budget.razor` — `/budget`: the current or chosen period with funds, groups, planned items and spending.
- `BudgetSettings.razor` — `/budget/settings`: groups, category assignments and the template.
- `Dictionaries.razor` — `/dictionaries`: stores, items or categories with usage; rename for editors.
- `Logs.razor` — `/logs`: application log entries of a day, filtered by level and text.
- `Login.razor` — `/login`: sign-in form.

## Public API
Routes, built through `Routes` in the project root (for example `Routes.Receipt(id)`,
`Routes.ReceiptItems(filter)`, `Routes.Budget(periodId)`).

## Dependencies and flows
Each page reads its state from the address (`QueryReader`, `ListQueries`), loads data through `ExpenseApi`,
shows it with [../Components](../Components/README.md) and opens [../Dialogs](../Dialogs/README.md).
Changing a filter navigates to a new address and the page reloads on `LocationChanged`.

## Decisions, invariants, pitfalls
- The address is the single source of the filter, so the back button keeps working.
- Without a `from` in the address the receipts list starts at the first day of the previous month.
- Photo import: the browser re-encodes the photo as JPEG at most 2576 px on each side (what Claude reads; a
  larger photo would only be scaled down there), which keeps the upload under the API's 5 MB and the photo
  upright; afterwards differences from the printed total, a missing date and skipped lines stay on screen until
  dismissed, because reading a photo can go wrong.
- The JSON import reads a bit more than 1 MB so the API can report a too-large file.
- A new receipt line starts with the category of the last line, since receipts are usually typed in store order.
- The budget tab of the reports is the last one and missing for readers; the budget pages are linked only for
  editors and the API refuses others. The first budget period is proposed to start on the 5th (when the salary comes).
- "Save current as template" makes the current period, as changed during the month, the starting point of
  the next ones.
- After sign-in only addresses inside the app are followed, so a crafted link cannot send the user elsewhere.
- The Logs page is linked only for admins; the API refuses others.
