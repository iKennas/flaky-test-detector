import json
from pathlib import Path

import pytest

from flaky_test_detector.detector import analyze_runs, load_runs_from_file


SAMPLE_RUNS = [
    {
        "run_id": 1,
        "tests": [
            {"name": "test_login", "status": "pass"},
            {"name": "test_checkout", "status": "fail"},
            {"name": "test_stable", "status": "pass"},
        ],
    },
    {
        "run_id": 2,
        "tests": [
            {"name": "test_login", "status": "fail"},
            {"name": "test_checkout", "status": "pass"},
            {"name": "test_stable", "status": "pass"},
        ],
    },
    {
        "run_id": 3,
        "tests": [
            {"name": "test_login", "status": "pass"},
            {"name": "test_checkout", "status": "fail"},
            {"name": "test_stable", "status": "pass"},
        ],
    },
]


def test_detects_flaky_tests():
    report = analyze_runs(SAMPLE_RUNS)
    flaky_names = {t.name for t in report.flaky}
    assert "test_login" in flaky_names
    assert "test_checkout" in flaky_names
    assert "test_stable" not in flaky_names


def test_flakiness_score_peaks_near_half():
    report = analyze_runs(SAMPLE_RUNS)
    login = next(t for t in report.flaky if t.name == "test_login")
    assert login.pass_rate > 0
    assert login.pass_rate < 1
    assert login.flakiness_score > 0
    assert login.variance > 0


def test_load_runs_wrapper_object(tmp_path: Path):
    path = tmp_path / "runs.json"
    path.write_text(json.dumps({"runs": SAMPLE_RUNS}), encoding="utf-8")
    loaded = load_runs_from_file(path)
    assert len(loaded) == 3


def test_report_text():
    report = analyze_runs(SAMPLE_RUNS)
    text = report.to_text()
    assert "Flaky tests found: 2" in text
    assert "test_login" in text


def test_cli(tmp_path: Path, capsys):
    from flaky_test_detector.cli import main

    path = tmp_path / "history.json"
    path.write_text(json.dumps(SAMPLE_RUNS), encoding="utf-8")
    assert main([str(path)]) == 0
    assert "test_checkout" in capsys.readouterr().out


def test_min_runs_filter():
    report = analyze_runs(SAMPLE_RUNS[:1], min_runs=2)
    assert report.flaky == []
