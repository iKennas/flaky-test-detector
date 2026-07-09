"""CLI for flaky test detection."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from flaky_test_detector.detector import analyze_runs, load_runs_from_file


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Detect flaky tests from CI run JSON.")
    parser.add_argument("input", type=Path, help="JSON file with workflow run history")
    parser.add_argument("--min-runs", type=int, default=2, help="Minimum runs per test")
    parser.add_argument("--json", action="store_true", help="JSON report")
    parser.add_argument("-o", "--output", type=Path, help="Write report to file")
    args = parser.parse_args(argv)

    try:
        runs = load_runs_from_file(args.input)
        report = analyze_runs(runs, min_runs=args.min_runs)
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    text = report.to_json() if args.json else report.to_text()
    if args.output:
        args.output.write_text(text + "\n", encoding="utf-8")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
