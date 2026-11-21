"""Independently audit the consolidated 33 GEOM x 13-method experiment."""

import argparse
from collections import Counter
import hashlib
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from bcp_bench.result_audit import verify
from bcp_bench.benchmark import BASELINE_METHODS, COURSEWORK_13_EXTENSIONS, METHODS
from bcp_bench.datasets import discover_instances
from bcp_bench.summary import load_records
from bcp_bench.weighted_graph import load_graph


def check(path):
    rows = load_records([path])
    graph_paths = {load_graph(p).id: p for p in discover_instances("all")}
    ids = set(graph_paths)
    methods = (*BASELINE_METHODS, *COURSEWORK_13_EXTENSIONS)
    expected = {(identity, method, 0) for identity in ids for method in methods}
    actual = {(r["instance_id"], r["method"], r["repeat"]) for r in rows}
    if actual != expected or len(rows) != len(expected):
        raise ValueError("Incomplete, unexpected, or duplicate experiment jobs")
    originals = []
    portable_rows = []
    for row in rows:
        if (row["seed"], row["time_limit_s"], row["num_workers"]) != (47, 90, 1):
            raise ValueError("Unexpected seed, search budget, or worker count")
        if row["solve_time_s"] > row["time_limit_s"] + 30:
            raise ValueError("Timing exceeds the expected search budget tolerance")
        graph_path = graph_paths[row["instance_id"]]
        if hashlib.sha256(graph_path.read_bytes()).hexdigest() != row["instance_sha256"]:
            raise ValueError("Checksum differs from the current benchmark instance")
        spec = METHODS[row["method"]]
        if spec.encoding:
            config = row.get("sat_configuration", {})
            if (config.get("encoding"), config.get("search_strategy"), config.get("incremental")) != (
                    spec.encoding, spec.search_strategy, spec.module == "sat_incremental"):
                raise ValueError("SAT configuration does not match its method")
            if config.get("backend") not in ("m22", "mgh") or config.get("symmetry_breaking") is not False:
                raise ValueError("Unexpected SAT backend or symmetry policy")
        prior = row.get("recovery_history", [])
        if prior and row.get("environment", {}).get("os") != prior[0].get("environment", {}).get("os"):
            change = row.get("recovery_environment_change", {})
            if (change.get("original") != prior[0].get("environment", {}).get("os")
                    or change.get("actual") != row.get("environment", {}).get("os")
                    or row.get("recovery_reason") != "minisat22_linux_rerun"
                    or row.get("sat_configuration", {}).get("backend") != "m22"
                    or not change.get("docker_image")
                    or row["environment"]["packages"]["python-sat"] != prior[0]["environment"]["packages"]["python-sat"]):
                raise ValueError("Undocumented or incompatible recovery environment change")
        originals.append(prior[0] if prior else row)
        portable_rows.append({**row, "instance_path": str(graph_path)})
        if row.get("sat_configuration", {}).get("backend") == "mgh":
            change = row.get("recovery_backend_change", {})
            if (not prior or prior[0]["status"] != "ERROR"
                    or change.get("actual") != "mgh" or change.get("original") != "m22"):
                raise ValueError("Undocumented recovery backend change")
    verify(portable_rows, originals, recovery_backend="mgh")
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", nargs="?", type=Path,
                        default=ROOT / "results/raw/coursework-5a3319bb699b-full.jsonl")
    args = parser.parse_args()
    try:
        rows = check(args.input)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.error(str(exc))
    print(f"VERIFIED {len(rows)} unique jobs; all incumbents independently validated.")
    print(f"Statuses: {dict(Counter(r['status'] for r in rows))}")
    print(f"Recovered rows: {sum(bool(r.get('recovery_history')) for r in rows)}; "
          f"explicit MiniSatGH recovery rows: {sum(bool(r.get('recovery_backend_change')) for r in rows)}; "
          f"explicit Linux recovery rows: {sum(bool(r.get('recovery_environment_change')) for r in rows)}")


if __name__ == "__main__":
    main()
