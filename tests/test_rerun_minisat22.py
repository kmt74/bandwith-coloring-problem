"""Publishing retries must preserve the matrix, settings and every old result."""

import copy
import importlib.util
from pathlib import Path

import pytest


@pytest.fixture
def retry_module(monkeypatch):
    scripts = Path(__file__).resolve().parents[1] / "scripts"
    monkeypatch.syspath_prepend(str(scripts))
    spec = importlib.util.spec_from_file_location("rerun_m22_test", scripts / "rerun_full_minisat22.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def rows():
    original = {"instance_id": "GEOM90b", "method": "sat-order-repeated", "repeat": 0,
        "seed": 47, "time_limit_s": 90, "num_workers": 1, "instance_sha256": "checksum",
        "sat_configuration": {"backend": "m22", "encoding": "order", "search_strategy": "descending",
                              "incremental": False, "symmetry_breaking": False, "time_limit_policy": "thread-interrupt"},
        "environment": {"os": "Windows"}, "status": "ERROR", "validated": None,
        "experiment_id": "experiment"}
    gh = copy.deepcopy(original)
    gh["sat_configuration"]["backend"] = "mgh"
    gh.update(status="TIMEOUT", validated=True, recovery_history=[original],
              recovery_backend_change={"original": "m22", "actual": "mgh"})
    linux = copy.deepcopy(original)
    linux.update(status="OPTIMAL", validated=True, environment={"os": "Linux"})
    return original, gh, linux


def test_replacement_retains_original_native_failure_and_superseded_gh(retry_module, rows):
    original, gh, linux = rows
    old = copy.deepcopy(gh)
    unaffected = {**original, "instance_id": "GEOM20"}
    output = retry_module.replacements([gh, unaffected], [linux])
    result = output[0]
    assert result["sat_configuration"]["backend"] == "m22"
    assert result["recovery_history"][0] == original
    assert result["recovery_history"][1]["sat_configuration"]["backend"] == "mgh"
    assert "recovery_history" not in result["recovery_history"][1]
    assert "recovery_backend_change" not in result
    assert result["recovery_environment_change"]["actual"] == "Linux"
    assert output[1] is unaffected
    assert gh == old  # Building a candidate cannot mutate its source.


def test_subsequent_linux_rerun_keeps_original_windows_provenance(retry_module, rows):
    original, gh, linux = rows
    first, = retry_module.replacements([gh], [linux])
    second, = retry_module.replacements([first], [linux])
    assert second["recovery_history"][0] == original
    assert len(second["recovery_history"]) == 3
    assert second["recovery_environment_change"]["original"] == "Windows"


@pytest.mark.parametrize("change", ["missing", "duplicate", "seed", "policy", "backend", "encoding", "error"])
def test_invalid_retry_cannot_be_published(retry_module, rows, change):
    _, gh, linux = rows
    retries = [linux]
    if change == "missing":
        retries.clear()
    elif change == "duplicate":
        retries.append(linux)
    elif change == "seed":
        linux["seed"] += 1
    elif change == "error":
        linux["status"] = "ERROR"
    else:
        field = "time_limit_policy" if change == "policy" else change
        linux["sat_configuration"][field] = "different"
    with pytest.raises(ValueError):
        retry_module.replacements([gh], retries)
