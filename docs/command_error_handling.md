# Provisional command-file error handling

The program reads one JSON command per non-empty line and prints a JSON result with the original line number. The command and output formats are provisional; the official format has not been provided.

The included `examples/command_error_handling.jsonl` deliberately has invalid JSON on line 3. From the repository root, compare these modes:

```text
python -m src.main examples/command_error_handling.jsonl
python -m src.main --fail-on-error examples/command_error_handling.jsonl
python -m src.main --stop-on-error examples/command_error_handling.jsonl
```

- **Default:** print the error and continue processing later commands. For compatibility with the existing runner, handled command errors do not make the process exit nonzero.
- **`--fail-on-error`:** process all commands, then exit with code 1 if any command produced a handled error. A file without command errors exits with code 0.
- **`--stop-on-error`:** print results up to and including the first handled error, skip subsequent commands and exit with code 1. A file without command errors exits with code 0. If both flags are supplied, processing stops on the first error.

In Windows CMD, `echo %ERRORLEVEL%` immediately after running the program displays its exit code. Blank lines do not produce results but still count toward line numbers. For callers using Python, `run_commands(lines, stop_on_error=True)` provides the same stop behavior and returns the results processed so far.

The runner calculates each command inside a local 50-digit decimal context so that large accepted tonne quantities leave room for intermediate EC calculations. Tonne input validation keeps the existing 28-digit precision limit and three-decimal-place rule. A decimal arithmetic failure that still exceeds the supported calculation range is returned as `Decimal calculation could not be completed`, subject to the selected error mode. This context applies to the command runner; calling calculation functions directly does not automatically apply it. This is an implementation limit, not an official error message or rule ID.

Stopping is not a transaction or rollback: earlier successful commands remain in memory for the duration of that run. Some rejected operations can also cause a documented expiry transition when they discover an expired certificate. File-reading failures and unexpected programming errors are not converted into command results by these options. Records are not saved between runs, and official error messages and rule IDs remain unconfirmed.
