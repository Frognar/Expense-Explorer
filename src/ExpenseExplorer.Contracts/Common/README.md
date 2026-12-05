# Common

[↑ Parent](../README.md)

## Purpose
Types shared by several API areas: the page envelope of list responses and the sort direction.

## Contents
- `PageResponse.cs` — `PageResponse<T>(Items, Page, PageSize, TotalCount)`.
- `SortDirection.cs` — `Ascending` or `Descending`.

## Public API
- `PageResponse<T>` — one page of `Items`, the requested `Page` and `PageSize`, and the `TotalCount` of
  all matching entries. Used by the receipt, receipt-item and log lists.
- `SortDirection` — used by the receipt and receipt-item list requests.

## Dependencies and flows
No dependencies. Used by the other folders of this project, by the Application query interfaces, the API
and the frontend.

## Decisions, invariants, pitfalls
None.
