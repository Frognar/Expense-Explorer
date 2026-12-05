# Dialogs

[↑ Parent](../README.md)

## Purpose
MudBlazor dialogs for creating and changing data, and the confirmation helper.

## Contents
- `ReceiptDialog.razor` — creates a receipt, or changes the store and date of one.
- `ItemDialog.razor` — adds or changes a receipt line (amount and discount for the whole line); can hand back a line to duplicate.
- `DuplicateDialog.razor` — copies a receipt with all its items to another date.
- `AllegroDialog.razor` — imports an Allegro purchase e-mail, pasted from Gmail's "Show original" or as an `.eml` file.
- `RenameDialog.razor` — renames a store, item or category on every receipt; a name in use merges the two.
- `NewPeriodDialog.razor` — starts a budget period; after the first, the start may stay empty.
- `FundDialog.razor` — adds or changes an income or other change to a period's money.
- `PlanItemDialog.razor` — adds or changes a planned expense of a period.
- `GroupDialog.razor` — adds or renames a budget group.
- `Confirm.cs` — `Confirm.AskAsync(dialogs, text, question)`: true only when the user agrees.

## Public API
Opened with `IDialogService.ShowAsync<TDialog>(title, parameters)`; the dialog result carries the saved
response. Parameters such as `Receipt`, `Item`, `Copy`, `Category`, `Fund`, `Group`, `Position`, `GroupId`,
`Start`, `Kind`, `From` select between adding and changing.

## Dependencies and flows
Call `ExpenseApi` ([../Api](../Api/README.md)), show field errors from `ApiProblem.CodesFor(field)` and the
rest through `ProblemAlert`, and use inputs from [../Components](../Components/README.md). Opened from
[../Pages](../Pages/README.md).

## Decisions, invariants, pitfalls
- `FundDialog` takes the amount without a sign, since phone number keyboards often have no minus; a switch
  says whether it adds or takes away.
- `ItemDialog` shows what the line will cost before saving; a new line focuses the item name.
- `AllegroDialog` reads up to 8 MB so the API (limit 7 MB) can report a too-large e-mail instead of the
  browser failing.
- Some dialogs turn off MudBlazor's default focus, because the dialog otherwise took focus after the field
  and typing went nowhere.
