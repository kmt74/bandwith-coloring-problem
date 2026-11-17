"""Dataset coverage and CLI preflight without launching long experiments."""

import json
import runpy
import subprocess
import sys
from pathlib import Path

import pytest

from bcp_bench import benchmark, datasets
from bcp_bench.solvers.result_types import SolverResult


ROOT = Path(__file__).resolve().parents[1]


def test_random_generator_does_not_reintroduce_excluded_instance():
    generator = runpy.run_path(str(ROOT / "scripts/generate_random_bcp.py"))
    configurations = generator["benchmark_configurations"]()
    assert len(configurations) == len(set(configurations)) == 53
    assert (400, 0.5, 30, 42) not in configurations
    manifest = json.loads((ROOT / "data/benchmark_random/manifest.json").read_text(encoding="utf-8"))
    assert all((row["n"], row["p"], row["weight_max"], row["seed"]) in configurations
               for row in manifest)


def test_all_discovers_every_current_benchmark_manifest_and_excludes_examples():
    expected = {
        directory / row["filename"]
        for directory in datasets.benchmark_directories()
        for row in json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
    }
    paths = datasets.discover_instances("all")
    assert paths == sorted(expected)
    assert {p.parent.name for p in paths} == {"benchmark", "benchmark_real", "benchmark_random"}
    assert len(paths) == 51
    assert not any(p.stem == "ER_n400_p0.5_w30_s42" for p in paths)
    assert not any(p.name == "manifest.json" or p.parent.name == "examples" for p in paths)


def test_new_collections_and_nested_instances_are_discovered(tmp_path, monkeypatch):
    monkeypatch.setattr(datasets, "DATA_ROOT", tmp_path)
    selected = []
    for name in ("benchmark", "benchmark_future/nested", "examples"):
        directory = tmp_path / name
        directory.mkdir(parents=True)
        graph = directory / "graph.json"
        graph.write_text("{}", encoding="utf-8")
        (directory / "manifest.json").write_text("[]", encoding="utf-8")
        if name != "examples":
            selected.append(graph)
    assert datasets.discover_instances("all") == sorted(selected)
    assert datasets.discover_instances(tmp_path / "benchmark_future") == [selected[1]]
    assert datasets.discover_instances(selected[1]) == [selected[1]]
    with pytest.raises(ValueError, match="No JSON instances"):
        datasets.discover_instances(selected[1].parent / "manifest.json")


def test_all_dataset_runs_reach_the_new_families(tmp_path, monkeypatch):
    calls = []

    def invoke(method, graph, **kwargs):
        calls.append(graph.id)
        return SolverResult("TIMEOUT")

    monkeypatch.setattr(benchmark, "_invoke", invoke)
    monkeypatch.setattr(benchmark, "environment_metadata", lambda: {})
    rows = list(benchmark.run_benchmark("all", tmp_path / "all.jsonl", methods=["cp-sat"]))
    assert len(rows) == len(calls) == 51
    assert "c55_1_d1" in calls and "ER_n400_p0.1_w9_s42" in calls and "GEOM20b" in calls
    assert "ER_n400_p0.5_w30_s42" not in calls
    assert len(set(calls)) == 51
    assert all(row["status"] == "TIMEOUT" for row in rows)


@pytest.mark.parametrize("script", ["run_all.py", "run_benchmark.py"])
@pytest.mark.parametrize("selection", [[], ["--data", "all"]])
def test_default_and_all_dry_runs_cover_51_without_outputs(tmp_path, script, selection):
    proc = subprocess.run([sys.executable, str(ROOT / "scripts" / script), *selection,
                           "--dry-run", "--repeats", "3", "--time-limit", "60"],
                          cwd=tmp_path, capture_output=True, text=True, encoding="utf-8", timeout=30)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "51 instances x 20 methods x 3 repeats = 3060 runs" in proc.stdout
    assert "51 hours total" in proc.stdout
    assert "c55_1_d1:" in proc.stdout and "ER_n400_p0.1_w9_s42:" in proc.stdout
    assert "ER_n400_p0.5_w30_s42" not in proc.stdout
    assert not list(tmp_path.iterdir())


def test_dry_run_rejects_duplicate_ids_and_invalid_settings(tmp_path):
    graph = {"id": "duplicate", "vertices": 1, "edges": []}
    for name in ("a.json", "b.json"):
        (tmp_path / name).write_text(json.dumps(graph), encoding="utf-8")
    command = [sys.executable, str(ROOT / "scripts/run_benchmark.py"), "--data", str(tmp_path), "--dry-run"]
    proc = subprocess.run(command, capture_output=True, text=True, timeout=15)
    assert proc.returncode == 2 and "Duplicate instance IDs" in proc.stderr
    proc = subprocess.run([*command, "--workers", "0"], capture_output=True, text=True, timeout=15)
    assert proc.returncode == 2 and "positive integers" in proc.stderr
    assert len(list(tmp_path.iterdir())) == 2


def test_verify_dataset_checks_new_manifest_format(tmp_path):
    graph = {"id": "test", "vertices": 2, "edges": [[0, 1, 3]]}
    (tmp_path / "test.json").write_text(json.dumps(graph), encoding="utf-8")
    manifest = [{"id": "test", "filename": "test.json", "vertices": 2, "edges": 1, "density": 1.0}]
    path = tmp_path / "manifest.json"
    path.write_text(json.dumps(manifest), encoding="utf-8")
    command = [sys.executable, str(ROOT / "scripts/verify_dataset.py"), "--data", str(tmp_path)]
    proc = subprocess.run(command, capture_output=True, text=True, timeout=15)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    manifest[0]["edges"] = 2
    path.write_text(json.dumps(manifest), encoding="utf-8")
    proc = subprocess.run(command, capture_output=True, text=True, timeout=15)
    assert proc.returncode == 2 and "edges mismatch" in proc.stderr
