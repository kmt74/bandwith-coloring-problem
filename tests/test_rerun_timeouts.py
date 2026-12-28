"""Persistent-timeout selection and safe continuation of long experiments."""

import copy
import importlib.util
import json
from pathlib import Path

import pytest

from bcp_bench import benchmark
from bcp_bench.solvers.result_types import SolverResult

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("rerun_timeouts", ROOT / "scripts/rerun_timeouts.py")
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)


@pytest.fixture
def sources(tmp_path, monkeypatch):
    graphs = []
    for identity in ("always-hard", "partly-hard"):
        path = tmp_path / f"{identity}.json"
        path.write_text(json.dumps({"id": identity, "vertices": 2, "edges": [[0, 1, 2]]}), encoding="utf-8")
        graphs.append(path)
    inputs = []
    records = {}
    for index, seed in enumerate((47, 74, 47, 36, 113)):
        path = tmp_path / f"source-{index}.jsonl"
        path.write_text(str(index), encoding="utf-8")
        inputs.append(path)
        records[path] = [
            {"instance_id": identity, "method": method, "seed": seed,
             "run_id": f"run-{index}", "experiment_id": f"experiment-{index}",
             "status": ("FEASIBLE" if method == "cplex-mip" else "TIMEOUT")
             if identity == "always-hard" or method == "cplex-mip" or index != 4 else "OPTIMAL",
             "sat_configuration": {"backend": "m22"}}
            for identity in ("always-hard", "partly-hard") for method in runner.METHOD_ORDER]
    monkeypatch.setattr(runner, "check", lambda path, **kw: records[path])
    monkeypatch.setattr(runner, "discover_instances", lambda _: graphs)
    return inputs, records


def test_intersection_includes_feasible_but_requires_all_methods_in_all_five_runs(sources):
    inputs, _ = sources
    plan = runner.build_plan(inputs)
    assert plan["common_maps"] == ["always-hard"]
    assert len(plan["jobs"]) == plan["total_runs"] == 13
    assert plan["time_limit_s"] == 3600
    assert plan["search_budget_hours"] == 13
    assert plan["rounds"] == [{"seed": 47}]
    assert plan["persistent_pairs_per_method"]["cplex-mip"] == ["always-hard", "partly-hard"]
    expanded = runner.build_plan(inputs, selection="per-method", historical_seeds=True)
    assert len(expanded["jobs"]) == 14
    assert expanded["total_runs"] == 70
    assert [r["seed"] for r in expanded["rounds"]] == [47, 74, 47, 36, 113]


def test_duplicate_experiments_are_rejected_even_with_different_file_contents(sources):
    inputs, records = sources
    for row in records[inputs[-1]]:
        row["experiment_id"] = "experiment-0"
    with pytest.raises(ValueError, match="Duplicate experiment"):
        runner.build_plan(inputs)


def test_order_cpsat_filter_selects_only_the_four_requested_methods(sources):
    inputs, _ = sources
    methods = ["sat-order-repeated", "sat-order-incremental", "sat-order-incremental-binary", "cp-sat"]
    plan = runner.build_plan(inputs, methods=methods)
    assert {j["method"] for j in plan["jobs"]} == set(methods)
    assert set(plan["persistent_pairs_per_method"]) == set(methods)
    assert plan["common_maps"] == ["always-hard"]
    assert plan["total_runs"] == 4


def test_subset_runner_never_passes_unselected_methods_to_benchmark(tiny_plan, monkeypatch):
    plan, output, _ = tiny_plan
    original = runner.run_benchmark

    def restricted(*args, **kwargs):
        assert kwargs["methods"] == [j["method"] for j in plan["jobs"]]
        yield from original(*args, **kwargs)

    monkeypatch.setattr(runner, "run_benchmark", restricted)
    assert runner.run_plan(plan, output) == 0


def test_fewer_than_five_sources_and_duplicate_paths_are_rejected(sources):
    inputs, _ = sources
    for invalid in (inputs[:4], [*inputs[:4], inputs[0]]):
        with pytest.raises(ValueError, match="five distinct"):
            runner.build_plan(invalid)


@pytest.fixture
def tiny_plan(tmp_path, monkeypatch):
    graph = tmp_path / "edge.json"
    graph.write_text(json.dumps({"id": "edge", "vertices": 2, "edges": [[0, 1, 2]]}), encoding="utf-8")
    monkeypatch.setattr(runner, "discover_instances", lambda _: [graph])
    monkeypatch.setattr(benchmark, "discover_instances", lambda _: [graph])
    monkeypatch.setattr(benchmark, "environment_metadata", lambda: {})
    calls = []

    def solve(method, graph, **kwargs):
        assert kwargs["time_limit_s"] == 3600
        assert kwargs["num_workers"] == 1
        assert kwargs["sat_backend"] == "m22"
        calls.append(method)
        return SolverResult("OPTIMAL", {0: 1, 1: 3}, 3, 3)

    monkeypatch.setattr(benchmark, "invoke_isolated", solve)
    plan = {"rounds": [{"seed": 47}], "time_limit_s": 3600, "total_runs": 2,
            "jobs": [{"instance_id": "edge", "method": method, "instance_sha256": runner.digest(graph)}
                     for method in runner.METHOD_ORDER[:2]]}
    return plan, tmp_path / "output", calls


def test_prepare_writes_only_plan_and_resume_completes_then_skips_finished_jobs(tiny_plan):
    plan, output, calls = tiny_plan
    assert runner.run_plan(plan, output, prepare_only=True) == 0
    assert {p.name for p in output.iterdir()} == {"plan.json"}
    assert not calls
    assert runner.run_plan(plan, output, resume=True) == 0
    assert len(calls) == 2
    assert runner.run_plan(plan, output, resume=True) == 0
    assert len(calls) == 2
    assert len(list(output.glob("*.csv"))) == 2


def test_interrupted_run_keeps_complete_rows_and_resumes_only_missing_job(tiny_plan, monkeypatch):
    plan, output, calls = tiny_plan
    original = runner.run_benchmark

    def interrupted(*args, **kwargs):
        yield next(original(*args, **kwargs))
        raise KeyboardInterrupt

    monkeypatch.setattr(runner, "run_benchmark", interrupted)
    with pytest.raises(KeyboardInterrupt):
        runner.run_plan(plan, output)
    assert len(calls) == 1
    assert not (output / ".producer.lock").exists()
    monkeypatch.setattr(runner, "run_benchmark", original)
    assert runner.run_plan(plan, output, resume=True) == 0
    assert len(calls) == 2
    assert len(runner.load_records(list(output.glob("*.jsonl")))) == 2


def test_two_rounds_with_same_seed_remain_separate(tiny_plan):
    plan, output, calls = tiny_plan
    plan["rounds"] *= 2
    plan["total_runs"] = 4
    assert runner.run_plan(plan, output) == 0
    assert len(calls) == 4
    assert sorted(p.name for p in output.glob("*.jsonl")) == ["round-01-seed-47.jsonl", "round-02-seed-47.jsonl"]


@pytest.mark.parametrize("change", ["seed", "duplicate", "truncated", "coloring", "backend", "timing"])
def test_bad_checkpoint_is_rejected_before_more_solving(tiny_plan, change):
    plan, output, calls = tiny_plan
    runner.run_plan(plan, output)
    path = next(output.glob("*.jsonl"))
    rows = runner.load_records([path])
    if change == "seed":
        rows[0]["seed"] = 113
    elif change == "duplicate":
        rows.append(rows[0])
    elif change == "coloring":
        rows[0]["coloring"] = {"0": 1, "1": 1}
    elif change == "backend":
        rows[0]["sat_configuration"]["backend"] = "mgh"
    elif change == "timing":
        rows[0]["solve_time_s"] = 4000
    text = "\n".join(json.dumps(row) for row in rows) + ("" if change == "truncated" else "\n")
    path.write_text(text, encoding="utf-8")
    with pytest.raises(ValueError):
        runner.run_plan(plan, output, resume=True)
    assert len(calls) == 2
    assert not (output / ".producer.lock").exists()


def test_plan_changes_existing_output_and_active_lock_block_solving(tiny_plan):
    plan, output, calls = tiny_plan
    runner.run_plan(plan, output, prepare_only=True)
    with pytest.raises(ValueError, match="already exists"):
        runner.run_plan(plan, output)
    changed = copy.deepcopy(plan)
    changed["time_limit_s"] = 90
    with pytest.raises(ValueError, match="Plan differs"):
        runner.run_plan(changed, output, resume=True)
    lock = output / ".producer.lock"
    lock.write_text("active producer", encoding="utf-8")
    with pytest.raises(FileExistsError):
        runner.run_plan(plan, output, resume=True)
    assert lock.read_text(encoding="utf-8") == "active producer"
    assert not calls


def test_solver_errors_are_preserved_and_report_failure_without_blocking_other_jobs(tiny_plan, monkeypatch):
    plan, output, calls = tiny_plan
    original = benchmark.invoke_isolated

    def fail_first(method, *args, **kwargs):
        if method == runner.METHOD_ORDER[0]:
            raise RuntimeError("solver failure")
        return original(method, *args, **kwargs)

    monkeypatch.setattr(benchmark, "invoke_isolated", fail_first)
    assert runner.run_plan(plan, output) == 1
    rows = runner.load_records(list(output.glob("*.jsonl")))
    assert [r["status"] for r in rows] == ["ERROR", "OPTIMAL"]
    assert runner.run_plan(plan, output, resume=True) == 1
    assert len(calls) == 1
