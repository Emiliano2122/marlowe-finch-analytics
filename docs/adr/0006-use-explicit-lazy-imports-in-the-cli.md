# ADR-0006: Use explicit lazy imports (PEP 810) in the command-line tool

- **Date:** 2026-12-11
- **Status:** Accepted

## Context

The team is moving to Python 3.15 and asked whether explicit lazy imports (PEP 810)
are worth using in its command-line tools (R-13).

`marlowe-finch --help` only prints text, but `cli.py` imports the stage modules at
the top of the file. Those modules import pandas and pyarrow, and the CLI also imports
psycopg, so all of them load before the help appears.

## Method

`experiments/measure_startup.py` compares two scripts that expose the same commands:

- `cli_eager.py`: the real CLI, with normal imports.
- `cli_lazy.py`: a copy where `psycopg` and the five stage modules use `lazy import`.

Each measurement starts a new Python process running `script --help` and records the
wall-clock time. There are 30 runs per variant after 3 discarded warm-up runs, and the
runs of the two variants are interleaved so that slow moments affect both equally.

Environment: Python 3.15.2, macOS on an Intel Mac, dependencies installed with uv.
To reproduce: `uv run python experiments/measure_startup.py`.

## Results

| Variant | Min (ms) | Median (ms) | Mean (ms) | Std. dev. (ms) |
|---|---|---|---|---|
| eager | 957 | 973 | 987 | 44 |
| lazy | 78 | 80 | 84 | 11 |

At the median, lazy imports are **12.2 times faster** (893 ms less). The fastest eager
run (957 ms) is slower than the slowest typical lazy run, so the difference is far
larger than the run-to-run variation.

## Decision

Use lazy imports for the heavy modules in `src/marlowe_finch/cli.py`: `psycopg` and the
five stage modules. Keep normal imports everywhere else. The stage modules still import
pandas at the top, which is fine because they now load only when a command needs them.

## Alternatives considered

- **Keep normal imports.** Simplest, and it works on older Python versions, but showing
  the help takes about one second.
- **Import inside each command function.** Works on every Python version, but it hides
  the dependencies of the file inside function bodies.
- **Turn lazy imports on globally with an interpreter option.** Less explicit: the
  behaviour depends on how Python is started.

## Consequences

- `--help`, usage errors and other commands that do not run a stage start about
  12 times faster.
- Commands that do real work load the libraries once, when first used, so their total
  time hardly changes.
- The syntax needs Python 3.15. The project already requires it (`requires-python`).
- A missing or broken dependency is reported when a command first uses it, not at
  start-up.
- Tools must understand the syntax: ruff is configured with `target-version = "py315"`.
