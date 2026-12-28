"""Recovery must not invent search timing or overwrite completed measurements."""

import copy
import importlib.util
import json
from pathlib import Path

import pytest

from bcp_bench.benchmark import run_benchmark
from bcp_bench.solvers.result_types import SolverResult

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("retry_timeout_errors", ROOT / "scripts/retry_timeout_errors.py")
retry = importlib.util.module_from_spec(spec)
spec.loader.exec_module(retry)


@pytest.fixture
def experiment(tmp_path, monkeypatch):
    from bcp_bench import benchmark

    graph = tmp_path / "edge.json"
    graph.write_text(json.dumps({"id": "edge", "vertices": 2, "edges": [[0, 1, 2]]}), encoding="utf-8")
    monkeypatch.setattr(benchmark, "environment_metadata", lambda: {"os": "Windows", "packages": {"python-sat": "1.9.dev21"}})
    monkeypatch.setattr(benchmark, "invoke_isolated", lambda *args, **kw: SolverResult("OPTIMAL", {0: 1, 1: 3}, 3, 3))
    monkeypatch.setattr(benchmark, "discover_instances", lambda _: [graph])
    monkeypatch.setattr(retry, "discover_instances", lambda _: [graph])
    import rerun_timeouts
    monkeypatch.setattr(rerun_timeouts, "discover_instances", lambda _: [graph])
    source = tmp_path / "round-01-seed-47.jsonl"
    rows = list(run_benchmark(graph, source, methods=["sat-order-repeated", "cp-sat"],
                              time_limit_s=3600., seed=47, isolate_solvers=True))
    failed = rows[0]
    failed.update(status="ERROR", coloring=None, objective=None, best_bound=None, validated=None,
                  error_kind="NATIVE_CRASH", message="Native crash", solve_time_s=0., build_time_s=0., wall_time_s=345.)
    source.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
    plan = {"rounds": [{"seed": 47}], "time_limit_s": 3600.,
            "jobs": [{"instance_id": "edge", "method": r["method"], "instance_sha256": retry.checksum(graph)} for r in rows]}
    (tmp_path / "plan.json").write_text(json.dumps(plan), encoding="utf-8")
    return source, retry.load_records([source]), graph


def test_native_zero_is_unknown_and_wall_is_not_subtracted(experiment):
    _, rows, _ = experiment
    jobs = retry.budgets_for_errors(rows)
    assert len(jobs) == 1
    assert jobs[0]["runtime"] == "docker-linux"
    assert jobs[0]["previous_measured_search_s"] is None
    assert jobs[0]["retry_search_limit_s"] is None
    assert jobs[0]["original_wall_time_s"] == 345
    assert jobs[0]["budget_mode"].startswith("blocked")


def test_unknown_search_blocks_execution_without_creating_output(experiment, tmp_path):
    source, rows, _ = experiment
    output = tmp_path / "retries"
    with pytest.raises(ValueError, match="unknown"):
        retry.execute(source, rows, retry.checksum(source), retry.budgets_for_errors(rows), output)
    assert not output.exists()


def test_restart_is_explicit_and_marked_as_fresh_attempt(experiment):
    _, rows, _ = experiment
    job, = retry.budgets_for_errors(rows, restart_unmeasured=True)
    assert job["retry_search_limit_s"] == 3600
    assert job["previous_measured_search_s"] is None
    assert job["budget_mode"] == "fresh-attempt-previous-search-unknown"


def test_measured_search_reduces_only_search_budget(experiment):
    _, rows, _ = experiment
    measured = {retry.key(rows[0]): {"spent_search_s": 300, "evidence": "User-supplied search telemetry"}}
    job, = retry.budgets_for_errors(rows, measured=measured)
    assert job["retry_search_limit_s"] == 3300
    assert job["budget_mode"] == "remaining-measured-search"


@pytest.mark.parametrize("spent,evidence", [(float("nan"), "timer"), (-1, "timer"), (3601, "timer"), (True, "timer"), (300, "")])
def test_bad_timing_evidence_is_rejected(experiment, spent, evidence):
    _, rows, _ = experiment
    with pytest.raises(ValueError):
        retry.budgets_for_errors(rows, measured={retry.key(rows[0]): {"spent_search_s": spent, "evidence": evidence}})


def test_completed_source_is_validated_and_live_or_incomplete_sources_are_rejected(experiment):
    source, rows, _ = experiment
    checked, digest = retry.read_finished(source)
    assert checked == rows
    assert digest == retry.checksum(source)
    lock = source.parent / ".producer.lock"
    lock.touch()
    with pytest.raises(ValueError, match="producer lock"):
        retry.read_finished(source)
    lock.unlink()
    source.write_text(json.dumps(rows[0]) + "\n", encoding="utf-8")
    with pytest.raises(ValueError, match="incomplete"):
        retry.read_finished(source)


def test_recovery_and_resume_preserve_source_history_and_unaffected_job(experiment, tmp_path, monkeypatch):
    source, rows, graph = experiment
    source_bytes = source.read_bytes()
    output = tmp_path / "retries"
    jobs = retry.budgets_for_errors(rows, restart_unmeasured=True)
    calls = []

    def docker(settings, graph_path, target):
        calls.append(settings)
        assert settings["time_limit_s"] == 3600
        new = copy.deepcopy(rows[0])
        new.update(run_id="linux-retry", status="OPTIMAL", objective=3, best_bound=3,
                   coloring={"0": 1, "1": 3}, validated=True, error_kind=None, message="Solved",
                   environment={"os": "Linux-test", "packages": {"python-sat": "1.9.dev21"}})
        target.write_text(json.dumps(new) + "\n", encoding="utf-8")
        return new

    monkeypatch.setattr(retry, "docker_job", docker)
    assert retry.execute(source, rows, retry.checksum(source), jobs, output) == 0
    assert retry.execute(source, rows, retry.checksum(source), jobs, output, resume=True) == 0
    assert len(calls) == 1
    assert source.read_bytes() == source_bytes
    candidate = retry.load_records([output / "recovered-candidate.jsonl"])
    assert candidate[1] == rows[1]
    assert candidate[0]["recovery_history"] == [rows[0]]
    assert candidate[0]["recovery_budget"]["budget_mode"].startswith("fresh-attempt")
    assert candidate[0]["recovery_environment_change"]["actual"] == "Linux-test"


def test_retry_with_changed_settings_is_rejected(experiment):
    _, rows, graph = experiment
    old = rows[0]
    job, = retry.budgets_for_errors(rows, restart_unmeasured=True)
    new = copy.deepcopy(old)
    new["seed"] = 113
    with pytest.raises(ValueError, match="seed"):
        retry.validate_attempt(old, new, job, graph)


def test_dry_run_writes_nothing_and_never_calls_solver(experiment, capsys):
    source, _, _ = experiment
    before = {p.name: p.read_bytes() for p in source.parent.iterdir() if p.is_file()}
    assert retry.main(["--input", str(source), "--dry-run"]) == 0
    assert "selected ERROR=1" in capsys.readouterr().out
    after = {p.name: p.read_bytes() for p in source.parent.iterdir() if p.is_file()}
    assert after == before
