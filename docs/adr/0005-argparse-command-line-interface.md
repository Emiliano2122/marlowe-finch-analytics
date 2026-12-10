# ADR-0005: Standard-library `argparse` for the command-line interface

- **Date:** 2026-12-07 (recorded 2026-12-09)
- **Status:** Accepted

## Context

The client needs one tool with subcommands, `--help`, clear error messages and meaningful
exit codes (R-10). The team will also compare eager and lazy imports of heavy dependencies
(R-13), so the first version imports everything at the top of the module.

## Decision

Build the CLI with `argparse` and one plain function per subcommand
(`ingest`, `profile`, `clean`, `load`, `run`). Exit codes: `0` success, `1` missing file or
other runtime error, `2` usage error (set by `argparse`), `3` database error.

## Alternatives considered

- **Click or Typer.** Nicer syntax, but an extra dependency for five simple commands.
- **A single script with flags.** Harder to read and to test.

## Consequences

- No new dependency, and the commands are plain functions that are easy to test.
- Importing `cli.py` also imports pandas and psycopg, which makes `--help` slower than it
  needs to be. The lazy imports experiment (R-13) will measure this and record the decision
  in a separate ADR.
