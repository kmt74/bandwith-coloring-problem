"""Consolidation must preserve experiment settings and reject invalid replacements."""

import copy
import hashlib
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def experiment(tmp_path):
    from bcp_bench import result_audit as module
    graph = tmp_path / "edge.json"
    graph.write_text(json.dumps({"id": "edge", "vertices": 2, "edges": [[0, 1, 2]]}), encoding="utf-8")
    row = {"instance_id": "edge", "instance_path": str(graph),
           "instance_sha256": hashlib.sha256(graph.read_bytes()).hexdigest(),
           "method": "sat-order-repeated", "repeat": 0, "seed": 47, "time_limit_s": 90,
           "num_workers": 1, "sat_configuration": {"backend": "m22", "encoding": "order"},
           "status": "OPTIMAL", "coloring": {0: 1, 1: 3}, "objective": 3, "best_bound": 3,
           "validated": True, "wall_time_s": 0.2, "build_time_s": 0.1, "solve_time_s": 0.1}
    return module, graph, row


def test_successful_rerun_can_replace_an_error_with_history(experiment):
    module, _, row = experiment
    original = {**row, "status": "ERROR", "coloring": None, "objective": None, "validated": None}
    repaired = {**row, "recovery_history": [original]}
    module.verify([repaired], [original])


def test_backend_change_requires_explicit_recovery_and_original_failure(experiment):
    module, _, row = experiment
    original = {**row, "status": "ERROR", "coloring": None, "objective": None, "validated": None}
    repaired = copy.deepcopy(row)
    repaired["sat_configuration"]["backend"] = "mgh"
    repaired["recovery_reason"] = "native_crash"
    with pytest.raises(ValueError):
        module.verify([repaired], [original])
    module.verify([repaired], [original], recovery_backend="mgh")


@pytest.mark.parametrize("change", ["duplicate", "missing", "seed", "backend", "coloring", "error", "checksum", "bound"])
def test_invalid_consolidation_is_rejected(experiment, change):
    module, graph, row = experiment
    replacement = copy.deepcopy(row)
    rows = [replacement]
    if change == "duplicate":
        rows.append(replacement)
    elif change == "missing":
        rows.clear()
    elif change == "seed":
        replacement["seed"] = 48
    elif change == "backend":
        replacement["sat_configuration"]["backend"] = "mgh"
    elif change == "coloring":
        replacement["coloring"] = {0: 1, 1: 2}
    elif change == "error":
        replacement["status"] = "ERROR"
    elif change == "checksum":
        graph.write_text('{}', encoding="utf-8")
    else:
        replacement["best_bound"] = 2
    with pytest.raises(ValueError):
        module.verify(rows, [row])
