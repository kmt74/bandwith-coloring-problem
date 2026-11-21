"""Real child-process results and native-like exits must not kill the benchmark."""

import os
import sys

import pytest

pytest.importorskip("pysat")

from bcp_bench import benchmark, solver_process
from bcp_bench.solution_validator import validate_coloring
from bcp_bench.weighted_graph import WeightedGraph


def test_isolated_worker_solves_and_preserves_sat_metadata(tmp_path):
    import json

    graph = WeightedGraph("triangle", 3, [(0, 1, 1), (1, 2, 1), (0, 2, 1)])
    path = tmp_path / "graph.json"
    path.write_text(json.dumps(graph.to_dict()), encoding="utf-8")
    row, = benchmark.run_benchmark(path, tmp_path / "raw/out.jsonl", methods=["sat-order-repeated"],
                                   time_limit_s=1, seed=47, isolate_solvers=True)
    assert row["status"] == "OPTIMAL" and row["objective"] == 3
    assert row["validated"] and row["execution"]["mode"] == "isolated-process"
    assert row["sat_configuration"]["backend"] == "m22"
    assert row["seed"] == 47 and row["time_limit_s"] == 1
    assert validate_coloring(graph, row["coloring"]) == 3


@pytest.mark.parametrize("exit_code,error_kind", [
    (37, "WORKER_FAILURE"),
    pytest.param(-1073741819, "NATIVE_CRASH", marks=pytest.mark.skipif(os.name != "nt", reason="Windows exit status")),
])
def test_abrupt_child_exit_is_recorded_and_next_method_still_runs(tmp_path, monkeypatch, exit_code, error_kind):
    import json

    graph = WeightedGraph("edge", 2, [(0, 1, 3)])
    path = tmp_path / "graph.json"
    path.write_text(json.dumps(graph.to_dict()), encoding="utf-8")
    actual = solver_process.subprocess.Popen
    calls = []

    def crash_once(command, **kwargs):
        if "bcp_bench.solver_worker" in command:
            calls.append(command)
            if len(calls) == 1:
                command = [sys.executable, "-c", f"import os; os._exit({exit_code})"]
        return actual(command, **kwargs)

    monkeypatch.setattr(solver_process.subprocess, "Popen", crash_once)
    rows = list(benchmark.run_benchmark(path, tmp_path / "raw/out.jsonl",
                methods=["sat-order-repeated", "sat-order-incremental"], isolate_solvers=True))
    assert len(rows) == 2
    assert rows[0]["status"] == "ERROR" and rows[0]["error_kind"] == error_kind
    assert rows[0]["execution"]["exit_code"] & 0xffffffff == exit_code & 0xffffffff
    assert f"0x{exit_code & 0xffffffff:08X}" in rows[0]["message"]
    assert rows[1]["status"] == "OPTIMAL" and rows[1]["validated"]


def test_windows_access_violation_has_native_crash_code(tmp_path):
    failure = solver_process.IsolatedSolverError(-1073741819, tmp_path / "fatal.log")
    assert failure.error_kind == "NATIVE_CRASH"
    assert "0xC0000005" in str(failure)
