"""Resume interrupted coursework without rerunning or rewriting completed jobs."""

import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

from bcp_bench import benchmark
from bcp_bench.benchmark import BASELINE_METHODS, COURSEWORK_13_EXTENSIONS
from bcp_bench.progress import audit_coursework
from bcp_bench.solvers.result_types import SolverResult


ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def interrupted(tmp_path, monkeypatch):
    spec = importlib.util.spec_from_file_location("resume_runner_test", ROOT / "scripts/resume_coursework_13.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    monkeypatch.setattr(module, "ROOT", tmp_path)
    monkeypatch.setattr(module, "process_state", lambda *args, **kwargs: {"producer_detected": False})
    monkeypatch.setattr(benchmark, "environment_metadata", lambda: {})
    inputs = tmp_path / "inputs"
    inputs.mkdir()
    for identity in ("a", "b"):
        (inputs / f"{identity}.json").write_text(json.dumps({
            "id": identity, "vertices": 2, "edges": [[0, 1, 3]]}), encoding="utf-8")
    calls = []

    def invoke(method, graph, **kwargs):
        calls.append((graph.id, method, kwargs["random_seed"]))
        return SolverResult("OPTIMAL", {0: 1, 1: 4}, 4, 4)

    monkeypatch.setattr(benchmark, "_invoke", invoke)
    baseline = tmp_path / "run-baseline.jsonl"
    list(benchmark.run_benchmark(inputs, baseline, methods=list(BASELINE_METHODS), repeats=2, seed=47, time_limit_s=60))
    prefix = b"".join(baseline.read_bytes().splitlines(keepends=True)[:11])
    baseline.write_bytes(prefix)
    calls.clear()
    return module, inputs, baseline, prefix, calls


def test_resume_keeps_bytes_and_repeat_seeds_then_runs_only_selected_extensions(interrupted):
    module, inputs, baseline, prefix, calls = interrupted
    assert module.resume_coursework(baseline, data=inputs, repeats=2) == 0
    assert baseline.read_bytes().startswith(prefix)
    assert len(calls) == 41  # 32 original - 11 completed + 20 extension jobs.
    assert calls[0] == ("a", BASELINE_METHODS[3], 48)
    assert all(method in BASELINE_METHODS for _, method, _ in calls[:21])
    assert all(method in COURSEWORK_13_EXTENSIONS for _, method, _ in calls[21:])
    report = audit_coursework(baseline, data=inputs, repeats=2)
    assert report["ok"] and report["totals"]["completed"] == 52 and report["totals"]["remaining"] == 0
    calls.clear()
    assert module.resume_coursework(baseline, data=inputs, repeats=2) == 0
    assert not calls


def test_dry_run_does_not_change_or_create_files(interrupted, tmp_path):
    module, inputs, baseline, prefix, calls = interrupted
    before = set(tmp_path.rglob("*"))
    assert module.resume_coursework(baseline, data=inputs, repeats=2, dry_run=True) == 0
    assert not calls and baseline.read_bytes() == prefix
    assert set(tmp_path.rglob("*")) == before


def test_baseline_only_resumes_without_starting_extensions(interrupted):
    module, inputs, baseline, prefix, calls = interrupted
    assert module.resume_coursework(baseline, data=inputs, repeats=2, baseline_only=True) == 0
    assert len(calls) == 21 and baseline.read_bytes().startswith(prefix)
    assert not baseline.with_name("run-extended.jsonl").exists()


@pytest.mark.parametrize("kind", ["active", "settings", "partial"])
def test_bad_checkpoint_or_active_writer_is_rejected_before_any_solver(interrupted, monkeypatch, kind):
    module, inputs, baseline, _, calls = interrupted
    options = {"data": inputs, "repeats": 2}
    if kind == "active":
        monkeypatch.setattr(module, "process_state", lambda *args, **kwargs: {"producer_detected": True})
    elif kind == "settings":
        options["seed"] = 99
    else:
        with baseline.open("ab") as stream:
            stream.write(b'{"unfinished":')
    original = baseline.read_bytes()
    with pytest.raises(ValueError):
        module.resume_coursework(baseline, **options)
    assert not calls and baseline.read_bytes() == original


def test_os_lock_prevents_two_resume_processes(interrupted):
    module, _, baseline, _, _ = interrupted
    with module.checkpoint_lock(baseline):
        with pytest.raises(ValueError, match="Another resume"):
            with module.checkpoint_lock(baseline):
                pytest.fail("Second lock should not be acquired")
    with module.checkpoint_lock(baseline):
        pass


def test_resume_cli_preview_preserves_a_real_checkpoint(interrupted):
    _, inputs, baseline, prefix, _ = interrupted
    proc = subprocess.run([sys.executable, str(ROOT / "scripts/resume_coursework_13.py"),
                           "--baseline", str(baseline), "--data", str(inputs), "--repeats", "2", "--dry-run"],
                          capture_output=True, text=True, encoding="utf-8", timeout=30)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "skip 11 completed, run 21 missing" in proc.stdout and "run 20 missing" in proc.stdout
    assert baseline.read_bytes() == prefix


def test_continue_on_error_keeps_failure_and_attempts_extensions_then_can_resume_again(interrupted, monkeypatch):
    module, inputs, baseline, prefix, calls = interrupted
    actual = benchmark._invoke
    invoked = []

    def fail_once(method, graph, **kwargs):
        invoked.append(method)
        if len(invoked) == 1:
            return SolverResult("ERROR", error_kind="NATIVE_CRASH", message="Native process failed: 0xC0000005")
        return actual(method, graph, **kwargs)

    monkeypatch.setattr(benchmark, "_invoke", fail_once)
    assert module.resume_coursework(baseline, data=inputs, repeats=2, continue_on_error=True) == 1
    assert len(invoked) == 41 and baseline.read_bytes().startswith(prefix)
    assert baseline.with_name("run-extended.jsonl").is_file()
    report = audit_coursework(baseline, data=inputs, repeats=2, allow_solver_errors=True)
    assert report["ok"] and report["totals"]["remaining"] == 0
    assert len(report["solver_errors"]) == 1
    assert not audit_coursework(baseline, data=inputs, repeats=2)["ok"]
    invoked.clear()
    previous = baseline.read_bytes()
    assert module.resume_coursework(baseline, data=inputs, repeats=2, continue_on_error=True) == 1
    assert not invoked and baseline.read_bytes() == previous
