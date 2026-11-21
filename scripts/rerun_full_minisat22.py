"""Retry MiniSatGH recovery rows with MiniSat22 in the pinned Linux environment."""

import argparse
from collections import Counter
import hashlib
import json
import platform
from pathlib import Path
import sys
import uuid

from check_full_results import ROOT, check
from bcp_bench.result_audit import history, keep_awake
from bcp_bench.benchmark import run_benchmark
from bcp_bench.datasets import discover_instances
from bcp_bench.summary import load_records
from bcp_bench.weighted_graph import load_graph

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def selected_for_retry(row):
    return (row.get("sat_configuration", {}).get("backend") == "mgh"
            or row.get("recovery_reason") == "minisat22_linux_rerun")


def prior_failed_attempts(source, row):
    """Retain real diagnostic failures; never silently convert one to TIMEOUT."""
    previous = {r["run_id"] for r in row.get("recovery_history", [])}
    attempts = []
    for path in sorted((ROOT / "results/diagnostics").glob(source.stem + "-minisat22-*/*.jsonl")):
        for old in load_records([path]):
            if (old["status"] == "ERROR" and old["run_id"] not in previous
                    and all(old.get(k) == row.get(k) for k in (
                        "instance_id", "method", "repeat", "seed", "time_limit_s", "instance_sha256"))):
                attempts.append(history(old))
                previous.add(old["run_id"])
    return sorted(attempts, key=lambda r: r["started_at_utc"])


def replacements(rows, retries, failed_attempts=None):
    """Preserve every old result, including native failures and the GH fallback."""
    index = {(r["instance_id"], r["method"], r["repeat"]): r for r in retries}
    selected = {(r["instance_id"], r["method"], r["repeat"]) for r in rows
                if selected_for_retry(r)}
    if set(index) != selected or len(index) != len(retries):
        raise ValueError("Retry matrix does not match the selected recovery jobs")
    output = []
    for old in rows:
        key = (old["instance_id"], old["method"], old["repeat"])
        if key not in index:
            output.append(old)
            continue
        new = dict(index[key])
        for field in ("seed", "time_limit_s", "num_workers", "instance_sha256"):
            if new[field] != old[field]:
                raise ValueError(f"Changed {field}: {key}")
        for field in ("encoding", "search_strategy", "incremental", "symmetry_breaking"):
            if new["sat_configuration"][field] != old["sat_configuration"][field]:
                raise ValueError(f"Changed SAT {field}: {key}")
        if (new["sat_configuration"]["backend"] != "m22"
                or new["sat_configuration"]["time_limit_policy"] != old["sat_configuration"]["time_limit_policy"]
                or new["status"] == "ERROR" or new.get("validated") is not True):
            raise ValueError(f"Unsuccessful MiniSat22 retry: {key}")
        previous = history(old)
        previous.pop("recovery_history", None)
        new["recovery_history"] = [*old.get("recovery_history", []), previous,
                                   *(failed_attempts or {}).get(key, [])]
        new["recovery_reason"] = "minisat22_linux_rerun"
        new["recovery_environment_change"] = {
            "original": old.get("recovery_history", [old])[0]["environment"]["os"],
            "actual": new["environment"]["os"],
            "docker_image": "bcp-minisat22:1.9.dev21",
            "reason": "MiniSat22 native access violation reproduced on Windows; rerun on Linux",
            "runtime_comparison_caveat": "OS/container differs; exclude from the paired runtime cohort."}
        new["experiment_id"] = old["experiment_id"]
        output.append(new)
    return output


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=ROOT / "results/raw/coursework-5a3319bb699b-full.jsonl")
    parser.add_argument("--apply", action="store_true", help="Replace full JSONL only if all four retries pass validation")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    source = args.input.resolve()
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    rows = check(source)
    jobs = [r for r in rows if selected_for_retry(r)]
    print(f"Selected {len(jobs)} recovered SAT rows to retry with MiniSat22; build unlimited; search budget unchanged.", flush=True)
    for row in jobs:
        print(f"RERUN {row['instance_id']} {row['method']} seed={row['seed']} search={row['time_limit_s']:g}s", flush=True)
    if args.dry_run or not jobs:
        return 0
    if platform.system() != "Linux":
        parser.error("Use scripts/rerun_full_minisat22_docker.ps1; Windows MiniSat22 still reproduces the native crash")
    directory = ROOT / "results/diagnostics" / (source.stem + "-minisat22-" + uuid.uuid4().hex[:8])
    directory.mkdir(parents=True)
    graph_paths = {load_graph(p).id: p for p in discover_instances("all")}
    retries = []
    with keep_awake():
        for old in jobs:
            target = directory / f"{old['instance_id']}-{old['method']}.jsonl"
            print(f"START {old['instance_id']} {old['method']}", flush=True)
            row, = run_benchmark(graph_paths[old["instance_id"]], target, methods=[old["method"]],
                time_limit_s=old["time_limit_s"], seed=old["seed"], num_workers=old["num_workers"],
                isolate_solvers=True, sat_backend="m22")
            row["repeat"] = old["repeat"]
            retries.append(row)
            print(f"RESULT {row['instance_id']} {row['method']} {row['status']} objective={row['objective']} "
                  f"build={row['build_time_s']:.3f}s solve={row['solve_time_s']:.3f}s wall={row['wall_time_s']:.3f}s "
                  f"{row['message']}", flush=True)
    if any(r["status"] == "ERROR" for r in retries):
        print(f"Native/Python errors remain. Full JSONL unchanged. Retry results: {directory}", flush=True)
        return 1
    failures = {(r["instance_id"], r["method"], r["repeat"]): prior_failed_attempts(source, r) for r in jobs}
    combined = replacements(rows, retries, failures)
    candidate = directory / source.name
    with candidate.open("x", encoding="utf-8", newline="\n") as stream:
        for row in combined:
            stream.write(json.dumps(row, ensure_ascii=False, allow_nan=False) + "\n")
    check(candidate)
    if hashlib.sha256(source.read_bytes()).hexdigest() != digest:
        raise RuntimeError("Source changed during retries; refusing to replace it")
    if args.apply:
        # Validate before touching the source; atomic rename on this filesystem.
        candidate.replace(source)
        check(source)
        print(f"APPLIED {len(retries)} MiniSat22 retries; history retained. {dict(Counter(r['status'] for r in combined))}", flush=True)
        from build_full_report import main as build_report

        build_report(["--input", str(source)])
    else:
        print(f"VERIFIED candidate: {candidate}. Full JSONL unchanged. Use --apply to publish on a new run.", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
