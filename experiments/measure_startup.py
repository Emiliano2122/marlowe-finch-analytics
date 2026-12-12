"""Measure start-up time of ``--help`` with eager and lazy imports (R-13).

Run from the repository root:

    uv run python experiments/measure_startup.py

Each run starts a fresh Python process. Runs of the two variants are
interleaved, so slow moments on the machine affect both equally, and the first
runs are discarded as a warm-up.
"""

import statistics
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).parent
VARIANTS = {
    "eager": HERE / "cli_eager.py",
    "lazy": HERE / "cli_lazy.py",
}
RUNS = 30
WARMUP = 3


def run_once(script: Path) -> float:
    """Return the wall-clock time in milliseconds of ``script --help``."""
    start = time.perf_counter()
    subprocess.run(
        [sys.executable, str(script), "--help"], check=True, capture_output=True
    )
    return (time.perf_counter() - start) * 1000


def main() -> None:
    times: dict[str, list[float]] = {name: [] for name in VARIANTS}
    for i in range(WARMUP + RUNS):
        for name, script in VARIANTS.items():
            elapsed = run_once(script)
            if i >= WARMUP:
                times[name].append(elapsed)

    print(f"Python {sys.version.split()[0]}, {RUNS} runs per variant (ms)")
    print("variant | min | median | mean | stdev")
    print("---|---|---|---|---")
    for name, values in times.items():
        print(
            f"{name} | {min(values):.0f} | {statistics.median(values):.0f} | "
            f"{statistics.mean(values):.0f} | {statistics.stdev(values):.0f}"
        )
    eager = statistics.median(times["eager"])
    lazy = statistics.median(times["lazy"])
    print(f"Median speed-up: {eager / lazy:.1f}x ({eager - lazy:.0f} ms faster)")


if __name__ == "__main__":
    main()
