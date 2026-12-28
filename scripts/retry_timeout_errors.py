"""Retry only ERROR jobs after a timeout survey ends; keep the source unchanged."""

import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import uuid

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from rerun_timeouts import validate_checkpoint
from bcp_bench.benchmark import METHODS, run_benchmark
from bcp_bench.datasets import discover_instances
from bcp_bench.recovery import IMAGE, docker_job
from bcp_bench.result_audit import history, keep_awake, verify
from bcp_bench.summary import load_records, summarize, write_summary
from bcp_bench.weighted_graph import load_graph


def checksum(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def key(row):
    return row["instance_id"], row["method"], row["repeat"]


def read_finished(source):
    """Require a closed, complete, validated measurement round."""
    if (source.parent / ".producer.lock").exists():
        raise ValueError("Source producer lock exists; wait until the survey ends")
    plan = json.loads((source.parent / "plan.json").read_text(encoding="utf-8"))
    before = checksum(source)
    rows = load_records([source])
    seeds = {r["seed"] for r in rows}
    if len(seeds) != 1 or next(iter(seeds)) not in {r["seed"] for r in plan["rounds"]}:
        raise ValueError("Source round seed differs from its plan")
    rows = validate_checkpoint(source, plan, {"seed": next(iter(seeds))})
    expected = {(j["instance_id"], j["method"], 0) for j in plan["jobs"]}
    if len(rows) != len(expected) or {key(r) for r in rows} != expected:
        raise ValueError("Source round is incomplete; no retries may start yet")
    if checksum(source) != before:
        raise ValueError("Source changed while being checked")
    return rows, before


def budgets_for_errors(rows, *, restart_unmeasured=False, measured=None):
    """A native crash's zero solve time is missing telemetry, not a measurement."""
    measured = {} if measured is None else measured
    errors = {key(r): r for r in rows if r["status"] == "ERROR"}
    if set(measured) - set(errors):
        raise ValueError("Measured-search entries must refer only to source ERROR jobs")
    jobs = []
    for identity, old in errors.items():
        evidence = None
        spent = None
        if identity in measured:
            spent = measured[identity]["spent_search_s"]
            evidence = measured[identity].get("evidence")
            if not isinstance(evidence, str) or not evidence.strip():
                raise ValueError(f"Measured search time needs an evidence description: {identity}")
        elif (old.get("solve_time_s") or 0) > 0 and old.get("error_kind") not in ("NATIVE_CRASH", "WORKER_FAILURE"):
            spent = old["solve_time_s"]
            evidence = "Positive solve_time_s returned by the adapter before failure"
        if spent is not None:
            if type(spent) not in (float, int) or not math.isfinite(spent) or not 0 <= spent <= old["time_limit_s"]:
                raise ValueError(f"Invalid measured search time: {identity}")
            remaining = old["time_limit_s"] - spent
            mode = "remaining-measured-search"
        elif restart_unmeasured:
            remaining = old["time_limit_s"]
            mode = "fresh-attempt-previous-search-unknown"
        else:
            remaining = None
            mode = "blocked-previous-search-unknown"
        jobs.append({"instance_id": identity[0], "method": identity[1], "repeat": identity[2],
                     "seed": old["seed"], "original_search_limit_s": old["time_limit_s"],
                     "previous_measured_search_s": spent, "evidence": evidence,
                     "retry_search_limit_s": remaining, "budget_mode": mode,
                     "original_wall_time_s": old["wall_time_s"],
                     "runtime": "docker-linux" if old.get("error_kind") == "NATIVE_CRASH"
                     and METHODS[old["method"]].encoding else "local"})
    return jobs


def read_measured(path):
    if path is None:
        return {}
    items = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(items, list):
        raise ValueError("--spent-search must contain a JSON list")
    result = {}
    for item in items:
        identity = key(item)
        if identity in result:
            raise ValueError(f"Duplicate measured-search entry: {identity}")
        result[identity] = item
    return result


def validate_attempt(old, new, job, graph_path):
    for field, expected in (("instance_id", old["instance_id"]), ("method", old["method"]),
                            ("repeat", 0), ("seed", old["seed"]), ("num_workers", old["num_workers"]),
                            ("time_limit_s", job["retry_search_limit_s"]), ("instance_sha256", old["instance_sha256"])):
        if new.get(field) != expected:
            raise ValueError(f"Retry changed {field}: {key(old)}")
    if new.get("sat_configuration", {}) != old.get("sat_configuration", {}):
        raise ValueError(f"Retry changed SAT configuration: {key(old)}")
    if new.get("execution", {}).get("mode") != "isolated-process":
        raise ValueError("Retries must use isolated processes")
    if new["solve_time_s"] > job["retry_search_limit_s"] + 30:
        raise ValueError("Retry search time exceeds its budget tolerance")
    if job["runtime"] == "docker-linux":
        if not new.get("environment", {}).get("os", "").startswith("Linux"):
            raise ValueError("Native SAT recovery must record its actual Linux environment")
        if new["environment"]["packages"]["python-sat"] != old["environment"]["packages"]["python-sat"]:
            raise ValueError("Linux retry changed the PySAT release")
    if new["status"] != "ERROR":
        portable = {**new, "repeat": old["repeat"], "instance_path": str(graph_path)}
        verify([portable], [{**old, "time_limit_s": job["retry_search_limit_s"]}])


def atomic_jsonl(path, rows):
    temporary = path.with_name(f"{path.name}.{uuid.uuid4().hex}.tmp")
    try:
        with temporary.open("x", encoding="utf-8", newline="\n") as stream:
            for row in rows:
                stream.write(json.dumps(row, ensure_ascii=False, allow_nan=False) + "\n")
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def execute(source, rows, digest, jobs, output, *, resume=False):
    if any(j["retry_search_limit_s"] is None for j in jobs):
        raise ValueError("Previous search time is unknown. Supply measured --spent-search evidence, or explicitly choose --restart-unmeasured for fresh attempts")
    if source.resolve().is_relative_to(output.resolve()):
        raise ValueError("Retry output must be separate from the source checkpoint")
    if output.exists() and not resume:
        raise ValueError("Retry directory exists; use --resume or a new --output")
    if resume and not (output / "plan.json").is_file():
        raise ValueError("--resume requires an existing retry plan")
    output.mkdir(parents=True, exist_ok=True)
    lock = output / ".producer.lock"
    with lock.open("x", encoding="utf-8") as stream:
        stream.write(f"pid={os.getpid()}\n")
    try:
        plan = {"source": str(source.resolve()), "source_sha256": digest, "jobs": jobs}
        manifest = output / "plan.json"
        if resume:
            if json.loads(manifest.read_text(encoding="utf-8")) != plan:
                raise ValueError("Retry plan or source differs; keep the original options")
        else:
            manifest.write_text(json.dumps(plan, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        graphs = {load_graph(p).id: p.resolve() for p in discover_instances("all")}
        originals = {key(r): r for r in rows}
        attempts = {}
        # Check all persisted attempts before starting a solver.
        for index, job in enumerate(jobs, 1):
            path = output / f"retry-{index:02d}.jsonl"
            if path.exists() and not path.stat().st_size:
                path.unlink()  # Interrupted before a record was written; no measurement to discard.
            if path.exists() and path.stat().st_size:
                if not path.read_bytes().endswith(b"\n"):
                    raise ValueError(f"Incomplete retry checkpoint: {path}")
                new, = load_records([path])
                validate_attempt(originals[key(job)], new, job, graphs[job["instance_id"]])
                attempts[key(job)] = new
        for index, job in enumerate(jobs, 1):
            identity = key(job)
            if identity in attempts or job["retry_search_limit_s"] == 0:
                continue
            if checksum(source) != digest or (source.parent / ".producer.lock").exists():
                raise ValueError("Source changed or its producer restarted; refusing to retry")
            old = originals[identity]
            target = output / f"retry-{index:02d}.jsonl"
            print(f"START {identity} search={job['retry_search_limit_s']:g}s runtime={job['runtime']} mode={job['budget_mode']}", flush=True)
            settings = {**old, "time_limit_s": job["retry_search_limit_s"]}
            if job["runtime"] == "docker-linux":
                new = docker_job(settings, graphs[identity[0]], target)
            else:
                new, = run_benchmark(graphs[identity[0]], target, methods=[identity[1]],
                                      time_limit_s=job["retry_search_limit_s"], seed=old["seed"],
                                      num_workers=old["num_workers"], isolate_solvers=True, sat_backend="m22")
            validate_attempt(old, new, job, graphs[identity[0]])
            attempts[identity] = new
            print(f"DONE {identity} {new['status']} objective={new['objective']} solve={new['solve_time_s']:.3f}s", flush=True)
        candidate = []
        budget_by_key = {key(j): j for j in jobs}
        for old in rows:
            identity = key(old)
            new = attempts.get(identity)
            if new is None or new["status"] == "ERROR":
                candidate.append(old)
                continue
            recovered = {**new, "repeat": old["repeat"], "instance_path": str(graphs[identity[0]]),
                         "recovery_history": [*old.get("recovery_history", []), history(old)],
                         "recovery_budget": budget_by_key[identity],
                         "recovery_source_sha256": digest, "recovery_reason": "solver_error_retry"}
            if budget_by_key[identity]["runtime"] == "docker-linux":
                recovered["recovery_environment_change"] = {
                    "original": old["environment"]["os"], "actual": new["environment"]["os"],
                    "docker_image": IMAGE,
                    "runtime_comparison_caveat": "Linux recovery; exclude from paired Windows runtime comparisons"}
            candidate.append(recovered)
        if checksum(source) != digest:
            raise ValueError("Source changed; refusing to publish the recovered candidate")
        successful = [r for r in candidate if r["status"] != "ERROR"]
        if successful:
            verify(successful, successful)
        atomic_jsonl(output / "recovered-candidate.jsonl", candidate)
        for grouping in ("method", "instance"):
            target = output / f"recovered-{grouping}.csv"
            temporary = target.with_name(f"{target.name}.{uuid.uuid4().hex}.tmp")
            try:
                write_summary(summarize(candidate, grouping), temporary)
                temporary.replace(target)
            finally:
                temporary.unlink(missing_ok=True)
        unresolved = sum(r["status"] == "ERROR" for r in candidate)
        print(f"Candidate: {output / 'recovered-candidate.jsonl'}; unresolved ERROR={unresolved}. Source unchanged.", flush=True)
        return int(unresolved > 0)
    finally:
        lock.unlink()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=ROOT / "results/timeout-3600s-order-cpsat/round-01-seed-47.jsonl")
    parser.add_argument("--output", type=Path, default=ROOT / "results/timeout-3600s-order-cpsat/error-retries")
    parser.add_argument("--dry-run", action="store_true", help="Audit and list ERROR jobs; no output or solver calls")
    parser.add_argument("--resume", action="store_true", help="Validate and skip recorded retries, including failed retries")
    policy = parser.add_mutually_exclusive_group()
    policy.add_argument("--spent-search", type=Path, help="JSON list of measured spent_search_s with instance_id, method, repeat and evidence")
    policy.add_argument("--restart-unmeasured", action="store_true", help="Explicitly allow fresh full-budget attempts when prior search time is unknown; not a continuation")
    args = parser.parse_args(argv)
    try:
        source = args.input.resolve()
        rows, digest = read_finished(source)
        jobs = budgets_for_errors(rows, restart_unmeasured=args.restart_unmeasured, measured=read_measured(args.spent_search))
        print(f"Complete source: {len(rows)} jobs; selected ERROR={len(jobs)}; source SHA256={digest}", flush=True)
        for job in jobs:
            print(f"{job['instance_id']} {job['method']} previous_search={job['previous_measured_search_s']} "
                  f"retry_search={job['retry_search_limit_s']} mode={job['budget_mode']} runtime={job['runtime']}", flush=True)
        if args.dry_run or not jobs:
            return 0
        with keep_awake():
            return execute(source, rows, digest, jobs, args.output.resolve(), resume=args.resume)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
