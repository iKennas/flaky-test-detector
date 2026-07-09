"""Flaky test detector from CI run history."""

from flaky_test_detector.detector import FlakyReport, analyze_runs

__all__ = ["FlakyReport", "analyze_runs"]
