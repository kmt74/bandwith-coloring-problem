"""Result semantics, validation at the benchmark boundary, and actual CLI runs."""

import hashlib
import json
import subprocess
import sys
from pathlib import Path

import pytest

from bcp_bench import benchmark
from bcp_bench.solvers.result_types import SolverResult
from bcp_bench.weighted_graph import load_graph

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / "data/examples/weighted-edge.json"


@pytest.mark.parametrize("kwargs", [
    {"status": "OPTIMAL"}, {"status": "FEASIBLE"}, {"status": "bad"},
    {"status": "TIMEOUT", "objective": 2},
    {"status": "INFEASIBLE", "coloring": {0: 1}, "objective": 1},
    {"status": "OPTIMAL", "coloring": {0: 1}, "objective": 1, "best_bound": 0},
    {"status": "OPTIMAL", "coloring": {0: 1}, "objective": 2, "best_bound": 2},
    {"status": "TIMEOUT", "best_bound": float("inf")},
    {"status": "TIMEOUT", "build_time_s": -1},
    {"status": "TIMEOUT", "solve_time_s": float("nan")},
    {"status": "TIMEOUT", "num_variables": True},
    {"status": "TIMEOUT", "num_sat_calls": -1},
    {"status": "TIMEOUT", "build_time_s": 1, "wall_time_s": 0},
    {"status": "ERROR"},
])
def test_reject_contradictory_results(kwargs):
    with pytest.raises(ValueError):
        SolverResult(**kwargs)


def test_timeout_can_keep_incumbent_without_claiming_proof():
    res = SolverResult("TIMEOUT", coloring={0: 1, 1: 4}, objective=4, best_bound=2)
    assert res.to_dict()["status"] == "TIMEOUT"
    assert res.best_bound < res.objective
    assert SolverResult("OPTIMAL", coloring={}, objective=0, best_bound=0).objective == 0


@pytest.fixture
def isolated_environment(monkeypatch):
    monkeypatch.setattr(benchmark, "environment_metadata", lambda: {"python": sys.version})


def test_jsonl_repeats_order_metadata_and_append(tmp_path, monkeypatch, isolated_environment):
    calls = []

    def invoke(method, graph, **kwargs):
        calls.append((method, kwargs["random_seed"], kwargs["num_workers"], kwargs["upper_bound"]))
        return SolverResult("OPTIMAL", {0: 1, 1: 4}, 4, 4, num_variables=3, num_constraints=2)

    monkeypatch.setattr(benchmark, "_invoke", invoke)
    output = tmp_path / "raw.jsonl"
    methods = ["cp-sat", "sat-order-repeated"]
    rows = list(benchmark.run_benchmark(EXAMPLE, output, methods=methods, repeats=2, seed=10))
    assert calls == [(m, s, 1, 4) for s in [10, 11] for m in methods]
    assert len(rows) == 4
    saved = [json.loads(line) for line in output.read_text(encoding="utf-8").splitlines()]
    assert all(r["validated"] and r["status"] == "OPTIMAL" for r in saved)
    assert saved[0]["coloring"] == {"0": 1, "1": 4}
    assert rows[0]["instance_sha256"] == hashlib.sha256(EXAMPLE.read_bytes()).hexdigest()
    assert rows[0]["source"] == "handwritten-example"
    assert rows[0]["instance_metadata"] == {"known_optimum": 4}
    assert all(r["wall_time_s"] >= r["build_time_s"] + r["solve_time_s"] for r in rows)
    with pytest.raises(FileExistsError):
        list(benchmark.run_benchmark(EXAMPLE, output, methods=methods))
    appended = list(benchmark.run_benchmark(EXAMPLE, output, methods=["cp-sat"], append=True))
    assert appended[0]["run_id"] != rows[0]["run_id"]
    assert len(output.read_text(encoding="utf-8").splitlines()) == 5


@pytest.mark.parametrize("result,kind", [
    (SolverResult("FEASIBLE", {0: 1, 1: 2}, 2, 1), "INVALID_RESULT"),
    (SolverResult("FEASIBLE", {0: 4}, 4, 1), "INVALID_RESULT"),
    (SolverResult("INFEASIBLE"), "INVALID_RESULT"),
    (SolverResult("OPTIMAL", {0: 1, 1: 5}, 5, 5), "INVALID_RESULT"),
    (object(), "INVALID_RESULT"),
    (NotImplementedError("pending"), "NOT_IMPLEMENTED"),
    (ImportError("ortools absent"), "ENVIRONMENT"),
    (RuntimeError("license expired"), "LICENSE"),
    (RuntimeError("unexpected engine failure"), "SOLVER"),
])
def test_invalid_outputs_and_errors_are_recorded(tmp_path, monkeypatch, isolated_environment, result, kind):
    def invoke(*args, **kwargs):
        if isinstance(result, Exception):
            raise result
        return result

    monkeypatch.setattr(benchmark, "_invoke", invoke)
    row, = benchmark.run_benchmark(EXAMPLE, tmp_path / "out.jsonl", methods=["cp-sat"])
    assert row["status"] == "ERROR" and row["error_kind"] == kind
    assert row["objective"] is None and row["coloring"] is None


def test_one_failure_does_not_hide_other_methods(tmp_path, monkeypatch, isolated_environment):
    def invoke(method, *args, **kwargs):
        if method == "cplex-cp":
            raise ImportError("missing dependency")
        return SolverResult("TIMEOUT", best_bound=1)

    monkeypatch.setattr(benchmark, "_invoke", invoke)
    rows = list(benchmark.run_benchmark(EXAMPLE, tmp_path / "out.jsonl", methods=["cplex-cp", "cp-sat"]))
    assert [r["status"] for r in rows] == ["ERROR", "TIMEOUT"]
    assert rows[1]["validated"] is None


@pytest.mark.parametrize("kwargs", [
    {"repeats": 0}, {"repeats": True}, {"num_workers": 0}, {"time_limit_s": 0},
    {"time_limit_s": float("nan")}, {"time_limit_s": float("inf")}, {"seed": -1},
    {"seed": 2**31 - 1, "repeats": 2}, {"methods": []}, {"methods": ["unknown"]},
    {"methods": ["cp-sat", "cp-sat"]},
])
def test_invalid_settings_before_output(tmp_path, kwargs):
    output = tmp_path / "out.jsonl"
    with pytest.raises(ValueError):
        list(benchmark.run_benchmark(EXAMPLE, output, **kwargs))
    assert not output.exists()


def test_bad_dataset_before_output_and_ignore_manifest(tmp_path, isolated_environment):
    (tmp_path / "manifest.json").write_text("[]", encoding="utf-8")
    with pytest.raises(ValueError, match="No JSON instances"):
        benchmark.discover_instances(tmp_path)
    (tmp_path / "bad.json").write_text('{"id":"bad"}', encoding="utf-8")
    with pytest.raises(ValueError):
        list(benchmark.run_benchmark(tmp_path, tmp_path / "out.jsonl"))
    assert not (tmp_path / "out.jsonl").exists()


def test_real_cp_sat_examples_and_cli(tmp_path):
    pytest.importorskip("ortools")
    output = tmp_path / "real.jsonl"
    proc = subprocess.run([sys.executable, str(ROOT / "scripts/run_benchmark.py"),
                           "--data", str(ROOT / "data/examples"), "--methods", "cp-sat",
                           "--time-limit", "5", "--output", str(output)],
                          capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    rows = [json.loads(line) for line in output.read_text(encoding="utf-8").splitlines()]
    assert len(rows) == 6
    assert all(r["validated"] and r["status"] == "OPTIMAL" for r in rows)
    assert all(r["objective"] == r["instance_metadata"]["known_optimum"] for r in rows)


def test_missing_entry_point_is_an_explicit_error(tmp_path, monkeypatch, isolated_environment):
    monkeypatch.setitem(benchmark.METHODS, "cp-sat", benchmark.SolverSpec("ortools_cp_sat", "missing_entry_point"))
    rows = list(benchmark.run_benchmark(EXAMPLE, tmp_path / "missing.jsonl", methods=["cp-sat"]))
    assert len(rows) == 1
    assert all(r["error_kind"] == "NOT_IMPLEMENTED" for r in rows)


def test_cp_sat_timeout_is_not_optimal():
    pytest.importorskip("ortools")
    from bcp_bench.solvers.ortools_cp_sat import solve_bcp_ortools

    result = solve_bcp_ortools(load_graph(ROOT / "data/benchmark/GEOM120b.json"), time_limit_s=1e-9)
    assert result.status == "TIMEOUT"
    assert result.objective is not None and result.best_bound < result.objective


def test_cp_sat_invalid_model_is_error_not_timeout(monkeypatch):
    cp_model = pytest.importorskip("ortools.sat.python.cp_model")
    from bcp_bench.solvers.ortools_cp_sat import solve_bcp_ortools

    class InvalidSolver:
        parameters = type("Parameters", (), {})()

        def Solve(self, model):
            return cp_model.MODEL_INVALID

        def ResponseStats(self):
            return "Invalid test model"

    monkeypatch.setattr(cp_model, "CpSolver", InvalidSolver)
    result = solve_bcp_ortools(load_graph(EXAMPLE))
    assert result.status == "ERROR" and result.error_kind == "MODEL_INVALID"


def test_cli_all_methods_keep_all_records(tmp_path):
    for package in ("ortools", "pysat", "cplex", "gurobipy", "docplex"):
        pytest.importorskip(package)
    output = tmp_path / "all.jsonl"
    proc = subprocess.run([sys.executable, str(ROOT / "scripts/run_benchmark.py"),
                           "--data", str(EXAMPLE), "--methods", "all", "--output", str(output)],
                          capture_output=True, text=True, encoding="utf-8", timeout=60)
    rows = [json.loads(line) for line in output.read_text(encoding="utf-8").splitlines()]
    assert len(rows) == len(benchmark.METHODS) == 13
    errors = [row for row in rows if row["status"] == "ERROR"]
    if errors and all(row["error_kind"] in ("ENVIRONMENT", "LICENSE") for row in errors):
        pytest.skip("Optional engine or license unavailable: " + str(errors))
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert all(row["status"] == "OPTIMAL" and row["objective"] == 4 for row in rows)


def test_registry_covers_exactly_the_nine_sat_combinations():
    sat = [spec for spec in benchmark.METHODS.values() if spec.encoding]
    combinations = {(s.encoding, s.module, s.search_strategy) for s in sat}
    expected = {(enc, f"sat_{reuse}", strategy)
                for enc in ["pairwise", "order", "hybrid"]
                for reuse, strategy in [("repeated", "descending"), ("incremental", "descending"),
                                        ("incremental", "binary")]}
    assert len(sat) == 9 and combinations == expected
    assert len(benchmark.METHODS) == 13
    for enc in ["pairwise", "order"]:
        for reuse in ["repeated", "incremental"]:
            assert benchmark.METHODS[f"sat-{enc}-{reuse}"].search_strategy == "descending"


def test_new_sat_configuration_runs_through_cli_and_summary(tmp_path):
    pytest.importorskip("pysat")
    from bcp_bench.summary import load_records, summarize

    output = tmp_path / "sat.jsonl"
    proc = subprocess.run([sys.executable, str(ROOT / "scripts/run_benchmark.py"),
                           "--data", str(ROOT / "data/examples/triangle.json"),
                           "--methods", "sat-hybrid-incremental-binary", "--output", str(output)],
                          capture_output=True, text=True, encoding="utf-8", timeout=30)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    row, = load_records([output])
    assert row["status"] == "OPTIMAL" and row["validated"]
    from bcp_bench.solvers._sat_search import SAT_TIMEOUT_POLICY

    assert {k: row["sat_configuration"][k] for k in (
        "encoding", "search_strategy", "incremental", "backend", "symmetry_breaking")
    } == {"encoding": "hybrid", "search_strategy": "binary",
          "incremental": True, "backend": "m22", "symmetry_breaking": False}
    assert row["sat_configuration"]["time_limit_policy"] == SAT_TIMEOUT_POLICY
    assert row["num_sat_calls"] >= 1
    summary, = summarize([row])
    assert summary["mean_num_sat_calls_nonerror"] == row["num_sat_calls"]


def test_cli_lists_all_configurations_without_data_or_output():
    proc = subprocess.run([sys.executable, str(ROOT / "scripts/run_benchmark.py"), "--list-methods"],
                          capture_output=True, text=True, encoding="utf-8", timeout=15)
    assert proc.returncode == 0, proc.stderr
    assert len(proc.stdout.splitlines()) == 13
    assert "sat-hybrid-incremental-binary" in proc.stdout
    assert "sat-sequential" not in proc.stdout
    assert "repeated-binary" not in proc.stdout
