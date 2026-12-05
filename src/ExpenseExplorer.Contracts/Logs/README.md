# Logs

[↑ Parent](../README.md)

## Purpose
Query and response of the log panel endpoint `GET /api/v1/logs`, which reads the application's log files.

## Contents
- `LogContracts.cs` — `LogSeverity`, `LogListRequest`, `LogEntryResponse` and `LogListResponse`.

## Public API
- `LogSeverity` — `Verbose`, `Debug`, `Information`, `Warning`, `Error`, `Fatal`; names match Serilog's levels.
- `LogListRequest` — query string: `Day` (default today), `Level` (this level and every more serious one;
  default every level), `Search` (in message, source, exception and properties, ignoring case), `Page`,
  `PageSize` (default 50, at most 200).
- `LogEntryResponse(Timestamp, Level, Message, Source, Exception, Properties)` — `Properties` holds every
  other property as text, JSON for structured values.
- `LogListResponse(Day, Days, Entries)` — entries of one day (newest first) and every day that has a log
  file, newest first.

## Dependencies and flows
Depends on [../Common](../Common/README.md) (`PageResponse<T>`). Served by
[../../ExpenseExplorer.Api/Logs](../../ExpenseExplorer.Api/Logs/README.md); shown by the Logs page of
[../../ExpenseExplorer.Web](../../ExpenseExplorer.Web/README.md).

## Decisions, invariants, pitfalls
- The `LogSeverity` names must stay equal to Serilog's level names; the API parses the level of each
  file entry by name.
