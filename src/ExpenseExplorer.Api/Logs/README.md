# Logs

[↑ Parent](../README.md)

## Purpose
The admin log panel endpoint: reads the daily compact JSON (CLEF) files that Serilog writes and returns
filtered, paged entries.

## Contents
- `LogEndpoints.cs` — `GET /logs`, the `AddLogFiles` registration and the request parser.
- `LogFiles.cs` — lists the log files by day and reads them while Serilog keeps writing.
- `LogFileName.cs` — takes the day from a file name such as `expense-explorer-20261002.clef` or `..._001.clef`.
- `LogLine.cs` — parses one CLEF line into a `LogEntryResponse`.
- `LogQuery.cs` — the checked request: level and text filters, newest-first paging.
- `LogOptions.cs` — the `Logs` section of appsettings (`Directory`, default `logs`).

## Public API
- `GET /api/v1/logs` (`CanViewLogs`, admins only) with `LogListRequest` → `LogListResponse`.
- `builder.AddLogFiles()` registers `LogOptions` and `LogFiles`.

## Dependencies and flows
Uses [../../ExpenseExplorer.Contracts/Logs](../../ExpenseExplorer.Contracts/Logs/README.md) and
[../Http](../Http/README.md). Reads the files written by the Serilog `File` sink configured in
`appsettings.json` (see [../README.md](../README.md)).

## Decisions, invariants, pitfalls
- `Logs:Directory` must match the folder of the Serilog `File` sink.
- Files are opened with shared read/write/delete, so reading does not disturb Serilog.
- A line that is not a complete log entry (for example one still being written) is skipped.
- A missing `@l` means `Information`; `@@name` unescapes to a property named `@name`; `SourceContext`
  becomes `Source`.
- The whole day's file is read and filtered in memory for each request.
