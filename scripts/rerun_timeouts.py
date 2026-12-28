"""Audit five completed experiments and rerun persistent timeouts (3600s search)."""

import argparse
from collections import Counter
from contextlib import nullcontext
import hashlib
import json
import os
from pathlib import Path
import sys
import uuid

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from check_full_results import check
from bcp_bench.benchmark import BASELINE_METHODS, COURSEWORK_13_EXTENSIONS, METHODS, run_benchmark, validate_settings
from bcp_bench.datasets import discover_instances
from bcp_bench.result_audit import keep_awake, verify
from bcp_bench.summary import load_records, summarize, write_summary
from bcp_bench.weighted_graph import load_graph

SOURCE_IDS = ("5a3319bb699b", "7c9e0a9bfe48", "968c372a5ade", "c53cff09f2bc", "217761d0ad0d")
METHOD_ORDER = (*BASELINE_METHODS, *COURSEWORK_13_EXTENSIONS)
UNPROVEN = {"TIMEOUT", "FEASIBLE"}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build_plan(inputs, *, selection="common", time_limit=3600., seed=47, historical_seeds=False, methods=None):
    """Require five complete, distinct experiments before selecting any jobs."""
    selected_methods = validate_settings(METHOD_ORDER if methods is None else methods, 1, time_limit, seed, 1)
    method_order = tuple(m for m in METHOD_ORDER if m in selected_methods)
    if selection not in ("common", "per-method"):
        raise ValueError("Unknown selection")
    if len(inputs) != 5 or len({p.resolve() for p in inputs}) != 5:
        raise ValueError("Exactly five distinct input files are required")
    experiments, sources, hashes, experiment_ids = [], [], set(), set()
    for path in inputs:
        checksum = digest(path)
        rows = check(path, time_limit_s=90.)
        if digest(path) != checksum:
            raise ValueError(f"Source changed during audit: {path}")
        ids = {r.get("experiment_id") or r["run_id"] for r in rows}
        if checksum in hashes or experiment_ids.intersection(ids):
            raise ValueError("Duplicate experiment, including copies under another filename")
        hashes.add(checksum)
        experiment_ids.update(ids)
        if any(r.get("sat_configuration", {}).get("backend") != "m22"
               for r in rows if METHODS[r["method"]].encoding):
            raise ValueError("All source SAT jobs must use MiniSat22 (m22)")
        experiments.append({(r["instance_id"], r["method"]): r for r in rows})
        sources.append({"path": str(path.resolve()), "sha256": checksum,
                        "seed": rows[0]["seed"], "rows": len(rows),
                        "statuses": dict(sorted(Counter(r["status"] for r in rows).items()))})
    persistent = {key for key in experiments[0] if key[1] in method_order
                  and all(exp[key]["status"] in UNPROVEN for exp in experiments)}
    common = sorted(identity for identity in {key[0] for key in persistent}
                    if all((identity, method) in persistent for method in method_order))
    chosen = persistent if selection == "per-method" else {key for key in persistent if key[0] in common}
    graph_paths = {load_graph(p).id: p for p in discover_instances("all")}
    # Match the benchmark's dataset order, then its baseline-first method order.
    jobs = [{"instance_id": identity, "method": method,
             "instance_sha256": digest(graph_paths[identity])}
            for identity in graph_paths for method in method_order if (identity, method) in chosen]
    if not jobs:
        raise ValueError("No maps match the selection")
    rounds = [{"seed": source["seed"], "source_sha256": source["sha256"]} for source in sources] if historical_seeds else [{"seed": seed}]
    return {"schema_version": 1, "selection": selection, "time_limit_s": time_limit,
            "num_workers": 1, "isolated": True, "sat_backend": "m22",
            "status_rule": "TIMEOUT or FEASIBLE in all five sources (no optimality proof)",
            "sources": sources, "common_maps": common,
            "persistent_pairs_per_method": {m: sorted(i for i, method in persistent if method == m) for m in method_order},
            "rounds": rounds, "jobs": jobs, "total_runs": len(jobs) * len(rounds),
            "search_budget_hours": len(jobs) * len(rounds) * time_limit / 3600}


def validate_checkpoint(path, plan, round_settings):
    if not path.exists() or not path.stat().st_size:
        return []
    # Never append after an incomplete final JSON line, even if the JSON parses.
    if not path.read_bytes().endswith(b"\n"):
        raise ValueError(f"Checkpoint must end with a newline; inspect the final record: {path}")
    rows = load_records([path])
    expected = {(j["instance_id"], j["method"], 0): j for j in plan["jobs"]}
    seen, valid = set(), []
    graphs = {load_graph(p).id: p for p in discover_instances("all")}
    for row in rows:
        key = (row["instance_id"], row["method"], row["repeat"])
        if key not in expected or key in seen:
            raise ValueError(f"Unexpected or duplicate checkpoint job: {key}")
        seen.add(key)
        if (row["seed"], row["time_limit_s"], row["num_workers"], row["instance_sha256"]) != (
                round_settings["seed"], plan["time_limit_s"], 1, expected[key]["instance_sha256"]):
            raise ValueError(f"Checkpoint settings or input checksum differ: {key}")
        spec = METHODS[row["method"]]
        if spec.encoding:
            config = row.get("sat_configuration", {})
            if (config.get("backend"), config.get("encoding"), config.get("search_strategy"),
                    config.get("incremental"), config.get("symmetry_breaking")) != (
                    "m22", spec.encoding, spec.search_strategy, spec.module == "sat_incremental", False):
                raise ValueError(f"Checkpoint SAT configuration differs: {key}")
        if row.get("execution", {}).get("mode") != "isolated-process":
            raise ValueError(f"Checkpoint must use isolated processes: {key}")
        if row["solve_time_s"] > plan["time_limit_s"] + 30:
            raise ValueError(f"Checkpoint search timing exceeds tolerance: {key}")
        if row["status"] != "ERROR":
            valid.append({**row, "instance_path": str(graphs[row["instance_id"]])})
    if valid:
        verify(valid, valid)
    return rows


def run_plan(plan, output, *, resume=False, prepare_only=False):
    """Keep each measurement round separate, including the two seed-47 rounds."""
    if output.exists() and not resume:
        raise ValueError("Output directory already exists; use --resume or a new --output")
    if resume and not (output / "plan.json").is_file():
        raise ValueError("--resume requires an existing plan.json")
    output.mkdir(parents=True, exist_ok=True)
    lock = output / ".producer.lock"
    with lock.open("x", encoding="utf-8") as stream:
        stream.write(f"pid={os.getpid()}\n")
    try:
        manifest = output / "plan.json"
        if resume:
            if json.loads(manifest.read_text(encoding="utf-8")) != plan:
                raise ValueError("Plan differs from the saved plan; keep the original inputs and settings")
        else:
            manifest.write_text(json.dumps(plan, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        # Validate every round before starting any new solver.
        checkpoints = [(output / f"round-{index:02d}-seed-{settings['seed']}.jsonl", settings)
                       for index, settings in enumerate(plan["rounds"], 1)]
        saved = [validate_checkpoint(path, plan, settings) for path, settings in checkpoints]
        if prepare_only:
            print(f"Prepared: {manifest}; no solvers started.", flush=True)
            return 0
        selected = {(j["instance_id"], j["method"], 0) for j in plan["jobs"]}
        method_order = tuple(m for m in METHOD_ORDER if any(j["method"] == m for j in plan["jobs"]))
        identities = [load_graph(p).id for p in discover_instances("all")]
        all_jobs = {(identity, m, 0) for identity in identities for m in method_order}
        error_count = 0
        for (path, settings), rows in zip(checkpoints, saved):
            completed = {(r["instance_id"], r["method"], r["repeat"]) for r in rows}
            pending = [j for j in plan["jobs"] if (j["instance_id"], j["method"], 0) not in completed]
            position = len(rows)

            def announce_next():
                if pending:
                    job = pending[0]
                    print(f"START {path.stem} [{position + 1}/{len(plan['jobs'])}] "
                          f"{job['instance_id']} {job['method']} search={plan['time_limit_s']:g}s", flush=True)

            announce_next()
            if pending:
                for row in run_benchmark("all", path, methods=list(method_order), repeats=1,
                                         seed=settings["seed"], time_limit_s=plan["time_limit_s"],
                                         num_workers=1, append=path.exists(), isolate_solvers=True,
                                         sat_backend="m22", skip_jobs=(all_jobs - selected) | completed):
                    rows.append(row)
                    pending.pop(0)
                    position += 1
                    print(f"DONE {row['instance_id']} {row['method']} {row['status']} "
                          f"objective={row['objective']} solve={row['solve_time_s']:.3f}s "
                          f"wall={row['wall_time_s']:.3f}s {row['message']}", flush=True)
                    announce_next()
            if pending:
                raise ValueError(f"Round is incomplete: {path}")
            validate_checkpoint(path, plan, settings)
            for grouping in ("method", "instance"):
                summary = output / f"{path.stem}-{grouping}.csv"
                temporary = summary.with_name(f"{summary.name}.{uuid.uuid4().hex}.tmp")
                try:
                    write_summary(summarize(rows, grouping), temporary)
                    temporary.replace(summary)
                finally:
                    temporary.unlink(missing_ok=True)
            error_count += sum(r["status"] == "ERROR" for r in rows)
        print(f"Finished {plan['total_runs']} jobs; ERROR={error_count}. Results: {output}", flush=True)
        return int(error_count > 0)
    finally:
        lock.unlink()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inputs", nargs=5, type=Path,
                        default=[ROOT / f"results/raw/coursework-{identity}-full.jsonl" for identity in SOURCE_IDS])
    parser.add_argument("--selection", choices=["common", "per-method"], default="common",
                        help="common: all selected methods unproven in all 5 runs; per-method: each method's persistent maps")
    parser.add_argument("--methods", nargs="+", choices=["all", *METHODS], default=["all"],
                        help="Restrict the survey to these methods (default: all 13)")
    parser.add_argument("--time-limit", type=float, default=3600., help="Search seconds per job; model build is additional")
    seeds = parser.add_mutually_exclusive_group()
    seeds.add_argument("--seed", type=int, default=47, help="Single measurement round (default: 47)")
    seeds.add_argument("--historical-seeds", action="store_true", help="Five rounds with original seeds, including both seed-47 rounds")
    parser.add_argument("--output", type=Path, default=ROOT / "results/timeout-3600s")
    parser.add_argument("--dry-run", action="store_true", help="Audit and print plan without writing or solving")
    parser.add_argument("--prepare-only", action="store_true", help="Save audited plan without starting solvers")
    parser.add_argument("--resume", action="store_true", help="Validate plan/checkpoints and skip all recorded jobs")
    args = parser.parse_args(argv)
    if args.dry_run and (args.prepare_only or args.resume):
        parser.error("--dry-run cannot be combined with --prepare-only or --resume")
    if "all" in args.methods and args.methods != ["all"]:
        parser.error("Use --methods all alone")
    try:
        plan = build_plan(args.inputs, selection=args.selection, time_limit=args.time_limit,
                          seed=args.seed, historical_seeds=args.historical_seeds,
                          methods=None if args.methods == ["all"] else args.methods)
        print("Verified 5 complete experiments (2145 jobs, 90s search per job).", flush=True)
        for source in plan["sources"]:
            print(f"  seed={source['seed']} {source['statuses']} SHA256={source['sha256']}", flush=True)
        print(f"Common maps: {', '.join(plan['common_maps'])}", flush=True)
        for method, maps in plan["persistent_pairs_per_method"].items():
            print(f"  {method}: {len(maps)} maps unproven in 5/5 runs", flush=True)
        print(f"Selection: {plan['selection']}; {len(plan['jobs'])} jobs/round; "
              f"seeds={[r['seed'] for r in plan['rounds']]}; {plan['total_runs']} jobs total.\n"
              f"Search: {plan['time_limit_s']:g}s/job; maximum nominal budget "
              f"{plan['search_budget_hours']:g} hours plus build/startup. Workers=1; MiniSat22; isolated processes.", flush=True)
        if args.dry_run:
            return 0
        with nullcontext() if args.prepare_only else keep_awake():
            return run_plan(plan, args.output.resolve(), resume=args.resume, prepare_only=args.prepare_only)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
