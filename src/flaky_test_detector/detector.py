"""Identify flaky tests from repeated CI run results."""

from __future__ import annotations

import json
import statistics
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass
class TestStats:
    name: str
    runs: int = 0
    passes: int = 0
    failures: int = 0
    outcomes: list[int] = field(default_factory=list)  # 1 pass, 0 fail

    @property
    def pass_rate(self) -> float:
        if self.runs == 0:
            return 0.0
        return self.passes / self.runs

    @property
    def variance(self) -> float:
        if len(self.outcomes) < 2:
            return 0.0
        return statistics.pvariance(self.outcomes)

    @property
    def is_flaky(self) -> bool:
        return self.passes > 0 and self.failures > 0

    @property
    def flakiness_score(self) -> float:
        """Higher = more flaky. Peaks when pass rate is ~50%."""
        if not self.is_flaky:
            return 0.0
        return 4.0 * self.pass_rate * (1.0 - self.pass_rate) * self.runs


@dataclass
class FlakyReport:
    total_runs: int
    tests: list[TestStats]
    flaky: list[TestStats]

    def to_text(self) -> str:
        lines = [
            f"Analyzed {self.total_runs} workflow run(s).",
            f"Flaky tests found: {len(self.flaky)}",
            "",
        ]
        if not self.flaky:
            lines.append("No flaky tests detected.")
            return "\n".join(lines)

        lines.append("Name                          Pass%  Var    Score  Pass/Fail")
        lines.append("-" * 62)
        for t in sorted(self.flaky, key=lambda x: -x.flakiness_score):
            lines.append(
                f"{t.name[:28]:<28}  {t.pass_rate * 100:5.1f}  {t.variance:.3f}  "
                f"{t.flakiness_score:5.2f}  {t.passes}/{t.failures}"
            )
        return "\n".join(lines)

    def to_json(self) -> str:
        payload = {
            "total_runs": self.total_runs,
            "flaky": [
                {
                    "name": t.name,
                    "runs": t.runs,
                    "passes": t.passes,
                    "failures": t.failures,
                    "pass_rate": t.pass_rate,
                    "variance": t.variance,
                    "flakiness_score": t.flakiness_score,
                }
                for t in sorted(self.flaky, key=lambda x: -x.flakiness_score)
            ],
        }
        return json.dumps(payload, indent=2)


def _ingest_run(data: dict[str, Any], stats: dict[str, TestStats]) -> None:
    tests = data.get("tests", [])
    for item in tests:
        name = item.get("name") or item.get("test") or "unknown"
        status = (item.get("status") or item.get("result") or "").lower()
        passed = status in {"pass", "passed", "success", "ok"}
        failed = status in {"fail", "failed", "error"}

        if name not in stats:
            stats[name] = TestStats(name=name)
        entry = stats[name]
        entry.runs += 1
        if passed:
            entry.passes += 1
            entry.outcomes.append(1)
        elif failed:
            entry.failures += 1
            entry.outcomes.append(0)


def analyze_runs(runs: list[dict[str, Any]], min_runs: int = 2) -> FlakyReport:
    stats: dict[str, TestStats] = {}
    for run in runs:
        _ingest_run(run, stats)

    tests = [s for s in stats.values() if s.runs >= min_runs]
    flaky = [t for t in tests if t.is_flaky]
    return FlakyReport(total_runs=len(runs), tests=tests, flaky=flaky)


def load_runs_from_file(path: Path) -> list[dict[str, Any]]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(raw, list):
        return raw
    if isinstance(raw, dict) and "runs" in raw:
        return raw["runs"]
    raise ValueError("expected a JSON array of runs or an object with a 'runs' key")
