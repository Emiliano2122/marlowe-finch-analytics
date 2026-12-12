"""Lazy-import version of the CLI for the startup experiment (R-13).

Same commands as ``marlowe_finch.cli``, but the heavy modules are imported with
explicit lazy imports (PEP 810, Python 3.15). They load on first use, so
``--help`` does not pay for pandas, pyarrow or psycopg.
"""

import argparse
import sys

lazy import psycopg
lazy from marlowe_finch import clean as clean_step
lazy from marlowe_finch import ingest as ingest_step
lazy from marlowe_finch import load as load_step
lazy from marlowe_finch import profile as profile_step
lazy from marlowe_finch import report as report_step

EXIT_OK = 0
EXIT_ERROR = 1  # missing file or other runtime problem
EXIT_DATABASE = 3  # PostgreSQL unreachable or query failed
# argparse itself exits with 2 on usage errors.


def cmd_ingest(args: argparse.Namespace) -> int:
    rows = ingest_step.ingest()
    print(f"Staged {rows:,} rows.")
    return EXIT_OK


def cmd_profile(args: argparse.Namespace) -> int:
    for key, value in profile_step.profile().items():
        print(f"{key}: {value}")
    return EXIT_OK


def cmd_clean(args: argparse.Namespace) -> int:
    for step in clean_step.clean():
        print(f"{step['rule']}: {step['before']:,} -> {step['after']:,}")
    return EXIT_OK


def cmd_load(args: argparse.Namespace) -> int:
    for table, count in load_step.load().items():
        print(f"{table}: {count:,} rows")
    return EXIT_OK


def cmd_report(args: argparse.Namespace) -> int:
    path = report_step.report()
    print(f"Dashboard written to {path}")
    return EXIT_OK


def cmd_run(args: argparse.Namespace) -> int:
    for command in (cmd_ingest, cmd_clean, cmd_load):
        command(args)
    return EXIT_OK


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="marlowe-finch",
        description="Marlowe & Finch sales and customer analytics toolkit.",
    )
    sub = parser.add_subparsers(dest="command", required=True, metavar="COMMAND")
    commands = {
        "ingest": (cmd_ingest, "Read the raw Excel export and stage it as Parquet."),
        "profile": (cmd_profile, "Count data-quality issues in the staged data."),
        "clean": (cmd_clean, "Apply the documented cleaning rules."),
        "load": (cmd_load, "Load the clean data into PostgreSQL (idempotent)."),
        "report": (cmd_report, "Run the SQL queries and build the HTML dashboard."),
        "run": (cmd_run, "Run ingest, clean and load in order."),
    }
    for name, (func, help_text) in commands.items():
        command = sub.add_parser(name, help=help_text, description=help_text)
        command.set_defaults(func=func)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except FileNotFoundError as error:
        print(f"error: {error}", file=sys.stderr)
        return EXIT_ERROR
    except psycopg.Error as error:
        print(f"database error: {error}", file=sys.stderr)
        return EXIT_DATABASE


if __name__ == "__main__":
    sys.exit(main())
