"""Benchmark the 8-worker reference scanner against a sequential scan.

Each registry lookup is replaced by a fixed simulated latency, so the result
measures the scanner's concurrency, not the network. The scanner checks at
most 25 references with at most 8 workers, so the ideal speedup is
25 / ceil(25 / 8) = 25 / 4 = 6.25x.

Run:  python benchmark_reference_scan.py [latency_ms] [repeats]
"""

from __future__ import annotations

import json
import statistics
import sys
import time
from pathlib import Path
from unittest.mock import patch

import main

LATENCY_S = (float(sys.argv[1]) if len(sys.argv) > 1 else 200.0) / 1000
REPEATS = int(sys.argv[2]) if len(sys.argv) > 2 else 5
DOIS = [f"10.5555/benchmark.{i:03d}" for i in range(25)]


def slow_lookup(doi: str) -> dict:
    time.sleep(LATENCY_S)
    return {"doi": doi, "retracted": False}


def scan_sequential(dois: list[str]) -> None:
    for doi in dois:
        main.retraction_watch_lookup(doi)


def scan_concurrent(dois: list[str]) -> None:
    main.check_reference_retractions(dois)


def timed(fn) -> float:  # noqa: ANN001
    started = time.perf_counter()
    fn(DOIS)
    return time.perf_counter() - started


def run() -> dict:
    with patch.object(main, "retraction_watch_lookup", side_effect=slow_lookup):
        sequential = [timed(scan_sequential) for _ in range(REPEATS)]
        concurrent = [timed(scan_concurrent) for _ in range(REPEATS)]
    seq, con = statistics.median(sequential), statistics.median(concurrent)
    return {
        "references": len(DOIS),
        "workers": 8,
        "simulated_registry_latency_ms": LATENCY_S * 1000,
        "repeats": REPEATS,
        "sequential_median_s": round(seq, 3),
        "concurrent_median_s": round(con, 3),
        "speedup": round(seq / con, 2),
        "ideal_speedup": 6.25,
    }


if __name__ == "__main__":
    result = run()
    print(json.dumps(result, indent=2))
    Path(__file__).with_name("benchmark_results.json").write_text(json.dumps(result, indent=2) + "\n")
