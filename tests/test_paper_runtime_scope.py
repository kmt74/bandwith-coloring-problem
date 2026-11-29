"""The current paper pools every retained measurement without altering timings."""

import csv
import importlib
import json
import math
from pathlib import Path
import statistics

import pytest


@pytest.fixture(scope="module")
def paper_data():
    root = Path(__file__).resolve().parents[1]
    import sys
    sys.path.insert(0, str(root / "report/paper/analysis"))
    module = importlib.import_module("common")
    raw = [json.loads(line) for path in (root / "results/raw").glob("*full.jsonl")
           for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    return root, module, raw


def test_all_graphs_and_linux_recoveries_enter_runtime(paper_data):
    _, common, raw = paper_data
    assert len(raw) == 2145
    assert not common.EXCLUDED
    for code in common.METHODS:
        rows = common.rt(code)
        assert len(rows) == 165
        assert len({row["instance_id"] for row in rows}) == 33
    recovered = [row for row in common.ROWS if row.get("recovery_environment_change")]
    assert len(recovered) == 24
    assert all(row["runtime"] for row in recovered)
    assert len(common.RECOVERED) == 8


def test_summary_uses_unmodified_full_sample_times(paper_data):
    root, common, raw = paper_data
    with (root / "report/paper/analysis/summary.csv").open(encoding="utf-8") as stream:
        summary = list(csv.DictReader(stream))
    for result in summary:
        selected = [row for row in raw if row["method"] == common.METHODS[result["code"]]]
        assert int(result["runtime_n"]) == len(selected) == 165
        for field, key in [("mean_build_s", "build_time_s"),
                           ("mean_solve_s", "solve_time_s")]:
            assert float(result[field]) == pytest.approx(statistics.mean(row[key] for row in selected))


def test_paired_speed_counts_include_recovered_graphs(paper_data):
    _, common, _ = paper_data
    pairs = common.paired("O-ID", "CS")
    complete = [(a, b) for a, b in pairs if a["status"] == b["status"] == "OPTIMAL"]
    assert len(pairs) == 165 and len(complete) == 125
    expected = math.exp(statistics.mean(
        math.log(max(b["solve_time_s"], .01) / max(a["solve_time_s"], .01))
        for a, b in complete))
    measured = common.comparison("O-ID", "CS")
    assert measured[4] == 125
    assert measured[5] == "120/5/0"
    assert measured[6] == pytest.approx(expected)
