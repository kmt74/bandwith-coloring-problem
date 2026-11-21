"""Audit checkpoints against the selected matrix, including partial live files."""

import hashlib
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest

from bcp_bench.benchmark import BASELINE_METHODS, COURSEWORK_13_EXTENSIONS, METHODS
from bcp_bench.progress import audit_coursework, read_snapshot


ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def checkpoint(tmp_path):
    inputs = tmp_path / "inputs"
    inputs.mkdir()
    for identity in ("a", "b"):
        (inputs / f"{identity}.json").write_text(json.dumps({
            "id": identity, "vertices": 2, "edges": [[0, 1, 3]]}), encoding="utf-8")
    baseline = tmp_path / "check-baseline.jsonl"
    extended = tmp_path / "check-extended.jsonl"

    def row(identity, method):
        result = {"run_id": "test", "instance_id": identity, "method": method, "repeat": 0,
                  "seed": 47, "time_limit_s": 60, "num_workers": 1,
                  "instance_sha256": hashlib.sha256((inputs / f"{identity}.json").read_bytes()).hexdigest(),
                  "status": "OPTIMAL", "coloring": {"0": 1, "1": 4}, "objective": 4,
                  "best_bound": 4, "validated": True, "build_time_s": 1, "solve_time_s": 1,
                  "wall_time_s": 2, "started_at_utc": "2026-11-18T00:00:00+00:00"}
        spec = METHODS[method]
        if spec.encoding:
            result["sat_configuration"] = {"encoding": spec.encoding, "search_strategy": spec.search_strategy,
                                           "incremental": spec.module == "sat_incremental"}
        return result

    def write(path, rows):
        path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")

    return inputs, baseline, extended, row, write


def test_partial_progress_is_pending_not_a_gap_and_uses_recorded_time(checkpoint):
    inputs, baseline, _, row, write = checkpoint
    rows = [row(identity, method) for identity in ("a", "b") for method in BASELINE_METHODS][:10]
    write(baseline, rows)
    report = audit_coursework(baseline, data=inputs, now=datetime(2026, 11, 18, 4, tzinfo=timezone.utc))
    assert report["ok"] and report["validations"] == 10
    assert report["phases"]["baseline"]["completed"] == 10
    assert report["phases"]["baseline"]["remaining"] == 6
    assert report["phases"]["baseline"]["completed_instances"] == 1
    assert not report["phases"]["baseline"]["holes"]
    assert report["phases"]["extended"]["remaining"] == 10
    assert report["phases"]["extended"]["reference_uses_other_phase"]
    assert report["totals"]["remaining"] == 16
    assert report["totals"]["historical_reference_remaining_s"] == 32
    assert report["timing"]["recorded_wall_s"] == 20
    assert report["timing"]["idle_since_last_result_s"] > 3 * 3600


def test_complete_run_has_no_pending_and_infers_extended_path(checkpoint):
    inputs, baseline, extended, row, write = checkpoint
    write(baseline, [row(identity, method) for identity in ("a", "b") for method in BASELINE_METHODS])
    write(extended, [row(identity, method) for identity in ("a", "b") for method in COURSEWORK_13_EXTENSIONS])
    report = audit_coursework(baseline, data=inputs)
    assert report["ok"] and report["totals"]["completed"] == 26
    assert report["totals"]["remaining"] == 0


def test_duplicates_extras_and_skipped_jobs_are_reported(checkpoint):
    inputs, baseline, _, row, write = checkpoint
    first = row("a", BASELINE_METHODS[0])
    duplicate = {**first, "run_id": "other-run"}
    write(baseline, [first, duplicate, row("a", "sat-hybrid-repeated"), row("a", BASELINE_METHODS[2])])
    report = audit_coursework(baseline, data=inputs)
    phase = report["phases"]["baseline"]
    assert not report["ok"]
    assert phase["completed"] == 2 and len(phase["duplicates"]) == len(phase["unexpected"]) == len(phase["holes"]) == 1


@pytest.mark.parametrize("change", [
    {"coloring": {"0": 1, "1": 2}, "objective": 2, "best_bound": 2},
    {"instance_sha256": "changed"}, {"num_workers": 2}, {"seed": 48},
    {"sat_configuration": {"encoding": "order", "search_strategy": "binary", "incremental": True}},
])
def test_validation_does_not_trust_stored_flags_or_mismatched_settings(checkpoint, change):
    inputs, baseline, _, row, write = checkpoint
    write(baseline, [{**row("a", BASELINE_METHODS[0]), **change}])
    report = audit_coursework(baseline, data=inputs, seed=47)
    assert not report["ok"] and report["totals"]["completed"] == 0


def test_live_partial_line_is_tolerated_but_invalid_complete_line_is_not(tmp_path):
    path = tmp_path / "live.jsonl"
    path.write_text('{"status":"OPTIMAL"}\n{"sta', encoding="utf-8")
    rows, issues, partial = read_snapshot(path)
    assert len(rows) == 1 and not issues and partial
    path.write_text('{"status":"OPTIMAL"}\ninvalid\n', encoding="utf-8")
    rows, issues, partial = read_snapshot(path)
    assert len(rows) == 1 and len(issues) == 1 and not partial


def test_extended_before_baseline_is_complete_is_an_issue(checkpoint):
    inputs, baseline, extended, row, write = checkpoint
    write(baseline, [row("a", BASELINE_METHODS[0])])
    write(extended, [row("a", COURSEWORK_13_EXTENSIONS[0])])
    report = audit_coursework(baseline, data=inputs)
    assert any("before the baseline phase is complete" in issue for issue in report["issues"])


def test_cli_writes_audit_and_missing_jobs_without_touching_checkpoint(checkpoint, tmp_path):
    inputs, baseline, _, row, write = checkpoint
    write(baseline, [row("a", BASELINE_METHODS[0])])
    original = baseline.read_bytes()
    output = tmp_path / "audit.json"
    proc = subprocess.run([sys.executable, str(ROOT / "scripts/check_coursework_progress.py"),
                           "--baseline", str(baseline), "--data", str(inputs), "--json-output", str(output)],
                          capture_output=True, text=True, encoding="utf-8", timeout=30)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    report = json.loads(output.read_text(encoding="utf-8"))
    assert report["totals"]["remaining"] == 25
    assert "No completion time of day" in proc.stdout
    assert baseline.read_bytes() == original
