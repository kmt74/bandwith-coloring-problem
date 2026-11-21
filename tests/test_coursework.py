"""Original coursework finishes across the dataset before extensions start."""

import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from bcp_bench.benchmark import BASELINE_METHODS, COURSEWORK_13_EXTENSIONS, EXTENDED_METHODS, METHODS
from bcp_bench.datasets import discover_instances

ROOT = Path(__file__).resolve().parents[1]
EXPECTED_BASELINE = (
    "sat-pairwise-repeated", "sat-pairwise-incremental",
    "sat-order-repeated", "sat-order-incremental",
    "cplex-cp", "cplex-mip", "gurobi-mip", "cp-sat",
)


def test_coursework_groups_preserve_the_original_four_sat_configurations():
    assert BASELINE_METHODS == EXPECTED_BASELINE
    assert len(EXTENDED_METHODS) == 5
    assert set(BASELINE_METHODS).isdisjoint(EXTENDED_METHODS)
    assert set(BASELINE_METHODS) | set(EXTENDED_METHODS) == set(METHODS)
    assert all(METHODS[name].search_strategy == "descending" for name in BASELINE_METHODS[:4])


def test_focused_matrix_is_three_encodings_times_three_approaches_plus_four_engines():
    chosen = (*BASELINE_METHODS, *COURSEWORK_13_EXTENSIONS)
    assert len(chosen) == len(set(chosen)) == 13
    sat = [METHODS[name] for name in chosen if METHODS[name].encoding]
    assert len(sat) == 9
    assert {(spec.encoding, spec.module, spec.search_strategy) for spec in sat} == {
        (encoding, module, strategy)
        for encoding in ("pairwise", "order", "hybrid")
        for module, strategy in (("sat_repeated", "descending"), ("sat_incremental", "descending"),
                                 ("sat_incremental", "binary"))}
    assert {name for name in chosen if not METHODS[name].encoding} == {"cplex-cp", "cplex-mip", "gurobi-mip", "cp-sat"}


def test_focused_script_dry_run_current_dataset_and_90s_search_budget(tmp_path):
    proc = subprocess.run([sys.executable, str(ROOT / "scripts/run_coursework_13.py"), "--dry-run"],
                          cwd=tmp_path, capture_output=True, text=True, encoding="utf-8", timeout=30)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    count = len(discover_instances("all"))
    assert f"{count} instances x 8 methods x 1 repeats = {count * 8} runs" in proc.stdout
    assert f"{count} instances x 5 methods x 1 repeats = {count * 5} runs" in proc.stdout
    assert proc.stdout.count("Search budget: 90s/run") == 2
    assert proc.stdout.index("baseline (8 methods)") < proc.stdout.index("extended (5 methods)")
    assert "12 methods" not in proc.stdout
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("baseline_only", [False, True])
def test_coursework_dry_run_default_data_and_no_output(tmp_path, baseline_only):
    command = [sys.executable, str(ROOT / "scripts/run_coursework_13.py"), "--dry-run", "--repeats", "1"]
    if baseline_only:
        command.append("--baseline-only")
    proc = subprocess.run(command, cwd=tmp_path, capture_output=True, text=True, encoding="utf-8", timeout=30)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    count = len(discover_instances("all"))
    assert f"{count} instances x 8 methods x 1 repeats = {count * 8} runs" in proc.stdout
    if baseline_only:
        assert "extended" not in proc.stdout
    else:
        assert f"{count} instances x 5 methods x 1 repeats = {count * 5} runs" in proc.stdout
        assert proc.stdout.index("baseline (8 methods)") < proc.stdout.index("extended (5 methods)")
    assert not list(tmp_path.iterdir())


@pytest.fixture
def runner(tmp_path, monkeypatch):
    spec = importlib.util.spec_from_file_location("coursework_runner_test", ROOT / "scripts/run_coursework_13.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    monkeypatch.setattr(module, "ROOT", tmp_path)
    interpreter = tmp_path / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    events = []
    failures = {}

    def fake_run(command, cwd):
        assert cwd == tmp_path
        script = Path(command[1]).name
        events.append((script, command))
        if script == "setup_environment.py":
            interpreter.parent.mkdir(parents=True, exist_ok=True)
            interpreter.touch()
        elif script == "run_benchmark.py":
            output = Path(command[command.index("--output") + 1])
            output.parent.mkdir(parents=True, exist_ok=True)
            output.write_text(json.dumps({"phase": output.stem}) + "\n", encoding="utf-8")
            return SimpleNamespace(returncode=failures.get("benchmark", 0))
        elif script == "summarize_results.py":
            output = Path(command[command.index("--output") + 1])
            output.parent.mkdir(parents=True, exist_ok=True)
            output.write_text("summary\n", encoding="utf-8")
        else:
            pytest.fail(f"Unexpected script: {script}")
        return SimpleNamespace(returncode=0)

    monkeypatch.setattr(module.subprocess, "run", fake_run)
    return module, events, failures


def test_all_baseline_runs_and_summaries_precede_extensions_with_one_setup(tmp_path, runner):
    module, events, _ = runner
    code = module.main(["--data", "all", "--output", str(tmp_path / "btl.jsonl"),
                        "--repeats", "2", "--seed", "47", "--time-limit", "120"])
    assert code == 0
    assert [name for name, _ in events] == [
        "setup_environment.py", "run_benchmark.py", "summarize_results.py", "summarize_results.py",
        "run_benchmark.py", "summarize_results.py", "summarize_results.py"]
    benchmarks = [command for name, command in events if name == "run_benchmark.py"]
    for command, methods, phase in zip(benchmarks, (BASELINE_METHODS, COURSEWORK_13_EXTENSIONS), ("baseline", "extended")):
        assert command[command.index("--methods") + 1:command.index("--time-limit")] == list(methods)
        assert command[command.index("--data") + 1] == "all"
        assert command[command.index("--seed") + 1] == "47"
        assert command[command.index("--repeats") + 1] == "2"
        assert command[command.index("--time-limit") + 1] == "120.0"
        assert command[command.index("--workers") + 1] == "1"
        assert "--isolated" in command
        assert Path(command[command.index("--output") + 1]).name == f"btl-{phase}.jsonl"
        for suffix in ("methods", "instances"):
            assert (tmp_path / "results/summary" / f"btl-{phase}-{suffix}.csv").is_file()


def test_baseline_only_and_regular_runner_method_selection(tmp_path, runner):
    module, events, _ = runner
    assert module.main(["--baseline-only", "--output", str(tmp_path / "btl.jsonl")]) == 0
    benchmarks = [command for name, command in events if name == "run_benchmark.py"]
    assert len(benchmarks) == 1
    assert benchmarks[0][benchmarks[0].index("--methods") + 1:benchmarks[0].index("--time-limit")] == list(BASELINE_METHODS)


def test_baseline_errors_keep_summaries_and_stop_extensions(tmp_path, runner):
    module, events, failures = runner
    failures["benchmark"] = 1
    assert module.main(["--output", str(tmp_path / "errors.jsonl")]) == 1
    assert sum(name == "run_benchmark.py" for name, _ in events) == 1
    assert sum(name == "summarize_results.py" for name, _ in events) == 2
    assert (tmp_path / "errors-baseline.jsonl").is_file()
    assert not (tmp_path / "errors-extended.jsonl").exists()


def test_selected_extensions_do_not_run_unselected_methods(tmp_path, runner):
    module, events, _ = runner
    selected = ["sat-hybrid-incremental", "sat-hybrid-incremental-binary"]
    assert module.main(["--output", str(tmp_path / "selected.jsonl"), "--extended-methods", *selected]) == 0
    benchmarks = [command for name, command in events if name == "run_benchmark.py"]
    assert len(benchmarks) == 2
    assert benchmarks[0][benchmarks[0].index("--methods") + 1:benchmarks[0].index("--time-limit")] == list(BASELINE_METHODS)
    assert benchmarks[1][benchmarks[1].index("--methods") + 1:benchmarks[1].index("--time-limit")] == selected


def test_focused_runner_uses_exactly_13_methods_and_baseline_only_still_works(tmp_path, runner):
    module, events, _ = runner
    assert module.main(["--output", str(tmp_path / "focused.jsonl")]) == 0
    benchmarks = [command for name, command in events if name == "run_benchmark.py"]
    actual = [command[command.index("--methods") + 1:command.index("--time-limit")] for command in benchmarks]
    assert actual == [list(BASELINE_METHODS), list(COURSEWORK_13_EXTENSIONS)]
    events.clear()
    assert module.main(["--baseline-only", "--skip-setup", "--output", str(tmp_path / "original.jsonl")]) == 0
    assert sum(name == "run_benchmark.py" for name, _ in events) == 1


@pytest.mark.parametrize("extra", [
    ["--baseline-only", "--extended-methods", "sat-hybrid-incremental"],
    ["--extended-methods", "sat-hybrid-incremental", "sat-hybrid-incremental"],
    ["--extended-methods", "cp-sat"],
])
def test_invalid_extension_selections_fail_before_setup(runner, extra):
    module, events, _ = runner
    with pytest.raises(SystemExit) as exc:
        module.main(extra)
    assert exc.value.code == 2
    assert not events


@pytest.mark.parametrize("existing", ["btl-baseline.jsonl", "btl-extended.jsonl", "results/summary/btl-extended-methods.csv"])
def test_all_phase_outputs_are_protected_before_setup(tmp_path, runner, existing):
    module, events, _ = runner
    path = tmp_path / existing
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("keep", encoding="utf-8")
    with pytest.raises(SystemExit) as exc:
        module.main(["--output", str(tmp_path / "btl.jsonl")])
    assert exc.value.code == 2
    assert not events and path.read_text(encoding="utf-8") == "keep"
