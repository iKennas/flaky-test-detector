# flaky-test-detector

Ingest GitHub Actions-style test result JSON from multiple workflow runs and flag tests that both pass and fail — ranked by variance and a simple flakiness score.

Built to turn a pile of `workflow_run` exports into "which tests should I fix first?"

## Run

```bash
pip install -e ".[dev]"
flaky-test-detector examples/sample-runs.json
```

JSON report:

```bash
flaky-test-detector examples/sample-runs.json --json -o report.json
```

## Input format

A JSON array of runs (or `{"runs": [...]}`). Each run needs a `tests` list with `name` and `status` (`pass` / `fail`).

```json
{
  "run_id": 101,
  "tests": [
    {"name": "tests/test_api.py::test_rate_limit", "status": "fail"}
  ]
}
```

Export tip: scrape job summaries or use the GitHub API's check-run annotations, then normalize to this shape.

## Scoring

| Signal | Meaning |
|--------|---------|
| Pass + fail in history | Candidate flaky test |
| Variance of outcomes | Higher = more oscillation |
| Flakiness score | `4 × pass_rate × (1 - pass_rate) × runs` |

Stable always-pass or always-fail tests are ignored.

## Layout

```
src/flaky_test_detector/
  detector.py    ingest + scoring
  cli.py         file I/O
examples/        sample run history
tests/
```

## Tests

```bash
pytest
```

## License

MIT — see [LICENSE](LICENSE).
