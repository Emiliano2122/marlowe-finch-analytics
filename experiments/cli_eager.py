"""Baseline for the startup experiment (R-13): the real CLI.

It imports pandas, pyarrow and psycopg at start-up, even for ``--help``.
"""

import sys

from marlowe_finch.cli import main

if __name__ == "__main__":
    sys.exit(main())
