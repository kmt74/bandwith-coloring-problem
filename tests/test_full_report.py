"""Keep backend recovery and graph scale from biasing reported comparisons."""

import importlib.util
from pathlib import Path

import pytest


@pytest.fixture
def reporting(monkeypatch):
    scripts = Path(__file__).resolve().parents[1] / "scripts"
    monkeypatch.syspath_prepend(str(scripts))
    spec = importlib.util.spec_from_file_location("full_report_test", scripts / "build_full_report.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def record(graph, method, objective, **extras):
    return {"instance_id": graph, "method": method, "objective": objective,
            "status": "OPTIMAL", "validated": True, "vertices": 2, "edges": 1,
            "best_bound": objective, "wall_time_s": 3, "build_time_s": 1,
            "solve_time_s": 2, "sat_configuration": {"backend": "m22"}, **extras}


def test_runtime_uses_identical_graphs_for_every_method(reporting):
    rows = [record(graph, method, 10) for graph in ("GEOM20", "GEOM30")
            for method in ("sat-order-repeated", "cp-sat")]
    recovered = rows[0]
    recovered.update(sat_configuration={"backend": "mgh"},
                     recovery_backend_change={"original": "m22", "actual": "mgh"},
                     recovery_reason="native_crash",
                     recovery_history=[{**recovered, "status": "ERROR", "error_kind": "NATIVE_CRASH"}])
    tables, cohort, excluded = reporting.build_tables(rows)
    assert cohort == {"GEOM30"}
    assert excluded == {"GEOM20"}
    for method in tables["methods"]:
        assert method["total"] == 2  # Both graphs remain in quality statistics.
        assert method["paired_runs"] == 1  # Including the CP method.
    assert len(tables["recoveries"]) == 1
    assert tables["recoveries"][0]["retained_crash_attempts"] == 1


def test_gap_is_normalized_per_graph_and_best_known_is_not_proof(reporting):
    rows = [record("GEOM20", "reference", 10), record("GEOM30", "reference", 100),
            record("GEOM20", "candidate", 11), record("GEOM30", "candidate", 110)]
    for row in rows:
        row.update(status="TIMEOUT", best_bound=1)
    tables, _, _ = reporting.build_tables(rows)
    candidate = next(r for r in tables["methods"] if r["method"] == "candidate")
    assert candidate["mean_gap_to_best_known_percent"] == pytest.approx(10)
    assert candidate["best_known_matches"] == 0
    assert all(r["proven_optimum"] is None for r in tables["instances"])
    assert all(r["best_known_objective"] > r["strongest_reported_lower_bound"]
               for r in tables["instances"])


def test_sleep_remeasurement_stays_in_runtime_cohort(reporting):
    old = record("GEOM110b", "sat-hybrid-incremental", 78, wall_time_s=23000)
    new = {**old, "wall_time_s": 90.6, "recovery_history": [old],
           "recovery_reason": "system_standby_contaminated_timing"}
    tables, cohort, excluded = reporting.build_tables([new])
    assert cohort == {"GEOM110b"} and not excluded
    assert tables["methods"][0]["paired_mean_wall_time_s"] == 90.6
    assert tables["methods"][0]["recovered_jobs"] == 1
    assert tables["methods"][0]["backend_recovery_jobs"] == 0


def test_minisat22_linux_recovery_is_excluded_despite_identical_backend(reporting):
    rows = [record(graph, "sat-order-repeated", 10)
            for graph in ("GEOM20", "GEOM30")]
    rows[0]["recovery_environment_change"] = {"original": "Windows", "actual": "Linux"}
    tables, cohort, excluded = reporting.build_tables(rows)
    assert cohort == {"GEOM30"} and excluded == {"GEOM20"}
    assert tables["methods"][0]["environment_recovery_jobs"] == 1
    assert tables["methods"][0]["backend_recovery_jobs"] == 0
    assert tables["methods"][0]["total"] == 2
