# Api

[↑ Parent](../README.md)

## Purpose
The frontend's typed client of the HTTP API and the helpers that keep list filters in the page address.
Authentication (adding the token) is done by the handler in [../Auth](../Auth/README.md).

## Contents
- `ExpenseApi.cs` — `ExpenseApi` with one method per endpoint used by the pages, `Suggestions` (stores, items, categories) and `DownloadedFile`.
- `ApiResult.cs` — `ApiResult<T>` (a value or an `ApiProblem`) and `ApiProblem` (HTTP status and error codes per field).
- `ListQueries.cs` — receipt, receipt-item and log filters to and from query strings; the default receipts filter.
- `QueryString.cs` — builds a query string; empty values are left out, lists repeat their name.
- `QueryReader.cs` — reads values written by `QueryString`; anything unreadable counts as missing.

## Public API
- `ExpenseApi` — receipts (list, get, create, change, delete, duplicate, lines, CSV export, Biedronka /
  Allegro / photo import), receipt items, reports, logs, suggestions, name usage and rename, budget
  (periods, history, current or given period, funds, planned items, groups, category assignments, template).
  `ExpenseApi.PathOf(Suggestions)` gives `stores`, `items` or `categories`.

```csharp
ApiResult<ReceiptListResponse> result = await Api.ReceiptsAsync(filter);
if (!result.IsSuccess) { message = Language.Errors(result.Problem!.ErrorCodes.Values.SelectMany(c => c)); }
```

- `ApiProblem.CodesFor(field)` and `CodesOutside(fields…)` — codes for one field, or not tied to any of them.
- `ListQueries.ToQuery(...)`, `ToPageQuery(ReceiptListRequest)`, `ReceiptList(query, today)`,
  `ReceiptItemList(query)`, `LogList(query)`, `DefaultReceiptsFrom(today)`.

## Dependencies and flows
Depends on [../../ExpenseExplorer.Contracts](../../ExpenseExplorer.Contracts/README.md) for every request and
response type. Registered in `Program.cs` with an `HttpClient` whose handler is `BearerTokenHandler`. Pages
read their filter from the address with `QueryReader` + `ListQueries`, call `ExpenseApi`, and navigate to a
new address (built by `Routes`) to change the filter.

## Decisions, invariants, pitfalls
- Nothing throws for HTTP errors: every call returns `ApiResult<T>`. A non-success answer gives the
  `errorCodes` of the ProblemDetails, or `Http.<status>` under the empty field when there are none; an empty
  body gives `Http.EmptyResponse`.
- Endpoints answering 204, and every call typed `bool`, succeed with `true`.
- Filters in the address use the same names as the API, so a filtered view can be bookmarked, shared or
  reached with the back button.
- The receipts page address always names `from`: missing means the default (the first day of the previous
  month), present but empty means every date.
- Suggestions ask for at most 50 names.
