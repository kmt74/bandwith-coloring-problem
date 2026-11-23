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


def comparison_fixture():
    return [(label, [record(graph, method, 10, seed=seed, repeat=0,
                           instance_sha256=graph, time_limit_s=90, num_workers=1)
                    for graph in ("GEOM20", "GEOM30")
                    for method in ("sat-order-repeated", "cp-sat")])
            for label, seed in (("first", 47), ("second", 74), ("third", 47))]


def test_comparison_retains_runs_with_repeated_seed_and_uses_global_cohort(reporting):
    experiments = comparison_fixture()
    experiments[-1][1][0]["recovery_environment_change"] = {"original": "Windows", "actual": "Linux"}
    tables, cohort, excluded = reporting.comparison_tables(experiments)
    assert cohort == {"GEOM30"} and excluded == {"GEOM20"}
    assert [r["seed"] for r in tables["experiments"]] == [47, 74, 47]
    assert sum(r["total"] for r in tables["experiments"]) == 12
    assert len(tables["experiment-methods"]) == 6
    assert all(r["total"] == 6 and r["paired_runs"] == 3 for r in tables["methods"])
    assert "experiment_id" not in experiments[0][1][0]  # Input measurements remain untouched.


@pytest.mark.parametrize("change, message", [
    (lambda rows: rows.pop(), "same complete job matrix"),
    (lambda rows: rows.append(dict(rows[0])), "same complete job matrix"),
    (lambda rows: rows[0].update(time_limit_s=120), "different search budgets"),
    (lambda rows: rows[0].update(objective=11), "optimum or bound conflict"),
    (lambda rows: rows[0].update(instance_sha256="wrong"), "optimum or bound conflict"),
    (lambda rows: rows[0].update(sat_configuration={"backend": "mgh"}), "requires MiniSat22"),
])
def test_comparison_rejects_incomparable_or_inconsistent_data(reporting, change, message):
    experiments = comparison_fixture()
    change(experiments[-1][1])
    with pytest.raises(ValueError, match=message):
        reporting.comparison_tables(experiments)


def test_comparison_rejects_counting_a_copied_file_twice(reporting, tmp_path):
    files = [tmp_path / "one.jsonl", tmp_path / "copy.jsonl"]
    for path in files:
        path.write_text("same original measurement\n", encoding="utf-8")
    with pytest.raises(ValueError, match="byte-identical copy"):
        reporting.compare_reports(files)


def test_comparison_audit_link_requires_an_existing_file_and_compare_mode(reporting, tmp_path):
    with pytest.raises(ValueError, match="audit file does not exist"):
        reporting.compare_reports([], audit_path=tmp_path / "missing.json")
    with pytest.raises(SystemExit) as error:
        reporting.main(["--audit", str(tmp_path / "audit.json")])
    assert error.value.code == 2
