"""Repair must remeasure jobs, keep certificates honest, and preserve provenance."""

import copy
from datetime import datetime, timedelta, timezone
import hashlib
import json

import pytest

from bcp_bench import recovery


def test_standby_pairing_keeps_contiguous_transitions_and_open_interval():
    until = datetime(2026, 11, 21, 10, tzinfo=timezone.utc)
    events = [{"id": 506, "utc": "2026-11-21T08:00:00Z"},
              {"id": 507, "utc": "2026-11-21T08:20:00Z"},
              {"id": 506, "utc": "2026-11-21T08:20:00Z"},
              {"id": 507, "utc": "2026-11-21T09:00:00Z"},
              {"id": 506, "utc": "2026-11-21T09:30:00Z"}]
    intervals = recovery.intervals_from_events(events, until)
    assert [int((end-start).total_seconds()) for start, end in intervals] == [1200, 2400, 1800]


def test_short_sleep_overlap_is_detected_even_below_search_timeout():
    start = datetime(2026, 11, 21, 10, tzinfo=timezone.utc)
    row = {"started_at_utc": start.isoformat(), "wall_time_s": 12,
           "solve_time_s": 10, "time_limit_s": 90, "status": "OPTIMAL"}
    reasons, evidence = recovery.contamination(row, [(start+timedelta(seconds=2), start+timedelta(seconds=5))])
    assert reasons == ["system_standby_contaminated_timing"]
    assert evidence[0]["overlap_s"] == 3
    assert row["wall_time_s"] == 12  # Detect it; do not subtract sleep from measurements.
    assert not recovery.contamination(row, [(start+timedelta(seconds=12), start+timedelta(seconds=20))])[0]


def test_long_build_alone_is_not_a_search_budget_error():
    row = {"started_at_utc": "2026-11-21T10:00:00+00:00", "wall_time_s": 290,
           "build_time_s": 200, "solve_time_s": 90, "time_limit_s": 90, "status": "TIMEOUT"}
    assert recovery.contamination(row, []) == ([], [])


@pytest.fixture
def measured(tmp_path):
    graph = tmp_path / "edge.json"
    graph.write_text(json.dumps({"id": "edge", "vertices": 2, "edges": [[0, 1, 3]]}), encoding="utf-8")
    old = {"instance_id": "edge", "instance_path": str(graph), "method": "sat-order-repeated",
        "run_id": "original", "repeat": 0, "seed": 74, "time_limit_s": 90, "num_workers": 1,
        "instance_sha256": hashlib.sha256(graph.read_bytes()).hexdigest(),
        "sat_configuration": {"backend": "m22", "encoding": "order", "search_strategy": "descending",
                              "incremental": False, "symmetry_breaking": False, "time_limit_policy": "thread-interrupt"},
        "environment": {"os": "Windows", "packages": {"python-sat": "1.9.dev21"}},
        "status": "ERROR", "coloring": None, "objective": None, "best_bound": None,
        "validated": None, "wall_time_s": 2, "build_time_s": 0, "solve_time_s": 0,
        "error_kind": "NATIVE_CRASH", "message": "access violation"}
    new = {**copy.deepcopy(old), "status": "OPTIMAL", "run_id": "retry", "validated": True,
        "coloring": {0: 1, 1: 4}, "objective": 4, "best_bound": 4,
        "wall_time_s": .2, "build_time_s": .1, "solve_time_s": .1, "error_kind": None, "message": "proved"}
    return graph, old, new


def test_linux_repair_preserves_seed_budget_backend_and_original_failure(measured):
    graph, old, new = measured
    new["environment"]["os"] = "Linux"
    repaired = recovery.recovered_row(old, new, graph, ["solver_error"], [], [])
    assert repaired["seed"] == 74 and repaired["time_limit_s"] == 90
    assert repaired["sat_configuration"]["backend"] == "m22"
    assert repaired["recovery_history"] == [old]
    assert repaired["recovery_environment_change"]["actual"] == "Linux"
    assert old["status"] == "ERROR"


@pytest.mark.parametrize("change", ["seed", "backend", "coloring", "overrun"])
def test_wrong_retry_cannot_replace_a_record(measured, change):
    graph, old, new = measured
    if change == "seed":
        new["seed"] = 47
    elif change == "backend":
        new["sat_configuration"]["backend"] = "mgh"
    elif change == "coloring":
        new["coloring"] = {0: 1, 1: 2}
        new["objective"] = new["best_bound"] = 2
    else:
        new["solve_time_s"] = 4000
        new["wall_time_s"] = 4001
    with pytest.raises(ValueError):
        recovery.recovered_row(old, new, graph, ["solver_error"], [], [])


def test_concurrent_checkpoint_update_cannot_be_overwritten(tmp_path, measured):
    _, old, new = measured
    target = tmp_path / "checkpoint.jsonl"
    target.write_text(json.dumps(old)+"\n", encoding="utf-8")
    before = hashlib.sha256(target.read_bytes()).hexdigest()
    target.write_text("changed by another writer\n", encoding="utf-8")
    with pytest.raises(ValueError, match="changed during repair"):
        recovery.replace_checkpoint(target, [new], before)
    assert target.read_text(encoding="utf-8") == "changed by another writer\n"


def test_repair_only_replaces_failed_job_and_saves_exact_source(tmp_path, measured, monkeypatch):
    graph, old, new = measured
    old["started_at_utc"] = "2026-11-21T10:00:00+00:00"
    new["started_at_utc"] = "2026-11-21T12:00:00+00:00"
    good = copy.deepcopy(new)
    good["method"] = "sat-pairwise-repeated"
    good["sat_configuration"]["encoding"] = "pairwise"
    path = tmp_path / "test-baseline.jsonl"
    before = "".join(json.dumps(r)+"\n" for r in (old, good)).encode()
    path.write_bytes(before)
    monkeypatch.setattr(recovery, "ROOT", tmp_path)
    monkeypatch.setattr(recovery, "standby_intervals", lambda rows: [])
    monkeypatch.setattr(recovery, "discover_instances", lambda data: [graph])
    invocations = []

    def docker(old_row, graph_path, output):
        invocations.append((old_row["instance_id"], old_row["method"]))
        result = copy.deepcopy(new)
        result["environment"]["os"] = "Linux"
        return result

    monkeypatch.setattr(recovery, "docker_job", docker)
    assert recovery.repair_checkpoint(path) == 1
    after = [json.loads(s) for s in path.read_text(encoding="utf-8").splitlines()]
    assert invocations == [("edge", "sat-order-repeated")]
    assert after[0]["status"] == "OPTIMAL"
    assert after[1] == json.loads(json.dumps(good))
    assert (tmp_path / "results/diagnostics/test-baseline-repairs/original-checkpoint.jsonl").read_bytes() == before
