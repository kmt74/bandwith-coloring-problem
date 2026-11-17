"""Summary denominators, input diagnostics, and CSV output."""

import csv
import json

import pytest

from bcp_bench.summary import load_records, summarize, write_summary


def row(status, repeat=0, **kwargs):
    return {"run_id": "test", "instance_id": "GEOM20a", "method": "cp-sat", "repeat": repeat,
            "status": status, "wall_time_s": 3., "build_time_s": 1., "solve_time_s": 2., **kwargs}


def test_errors_and_timeouts_stay_in_denominator(tmp_path):
    records = [row("OPTIMAL", objective=5, best_bound=5, validated=True),
               row("FEASIBLE", 1, objective=6, best_bound=3, validated=True),
               row("TIMEOUT", 2), row("ERROR", 3, error_kind="LICENSE")]
    path = tmp_path / "raw.jsonl"
    path.write_text("\n".join(json.dumps(r) for r in records), encoding="utf-8")
    loaded = load_records([path])
    result, = summarize(loaded)
    assert result["total"] == 4 and result["proof_rate"] == .25
    assert result["with_incumbent"] == 2 and result["mean_objective_with_incumbent"] == 5.5
    assert result["nonerror_runs"] == 3 and result["timeout"] == result["error"] == 1
    assert json.loads(result["error_kinds"]) == {"LICENSE": 1}
    assert result["mean_peak_rss_bytes"] is None
    assert result["mean_num_sat_calls_nonerror"] is None  # Historical JSONL has no call counter.
    by_class, = summarize(loaded, "class")
    assert by_class["instance_class"] == "GEOMa"
    output = tmp_path / "summary.csv"
    write_summary([result], output)
    saved = list(csv.DictReader(output.open(encoding="utf-8-sig")))
    assert saved[0]["total"] == "4"
    with pytest.raises(FileExistsError):
        write_summary([result], output)


@pytest.mark.parametrize("records", [
    [row("BAD")], [row("OPTIMAL")], [row("FEASIBLE", objective=4, validated=False)],
    [row("TIMEOUT", wall_time_s=float("nan"))], [row("TIMEOUT"), row("TIMEOUT")],
])
def test_bad_records_rejected_with_location(tmp_path, records):
    path = tmp_path / "bad.jsonl"
    path.write_text("\n".join(json.dumps(r) for r in records), encoding="utf-8")
    with pytest.raises(ValueError, match="bad.jsonl:"):
        load_records([path])


def test_new_dataset_families_are_separate_in_class_summary():
    records = [row("TIMEOUT", instance_id=instance_id)
               for instance_id in ("GEOM20a", "ER_n100_p0.1_w9_s42", "c25_1_d3")]
    summaries = summarize(records, "class")
    assert {r["instance_class"] for r in summaries} == {
        "GEOMa", "synthetic_erdos_renyi", "real_world_mscap"}
    assert all(r["total"] == 1 for r in summaries)
