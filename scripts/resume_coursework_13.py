"""Continue missing coursework-13 jobs, retaining completed results and experiment settings."""

import argparse
import os
import sys
import uuid
from contextlib import contextmanager, nullcontext
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from bcp_bench.benchmark import BASELINE_METHODS, COURSEWORK_13_EXTENSIONS, run_benchmark
from bcp_bench.progress import audit_coursework, process_state, read_snapshot
from bcp_bench.summary import load_records, summarize, write_summary
from bcp_bench.result_audit import keep_awake

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


@contextmanager
def checkpoint_lock(baseline):
    """An OS lock is released even when the process is killed or Windows restarts."""
    path = Path(baseline).with_suffix(".resume.lock")
    with path.open("a+b") as stream:
        stream.seek(0, os.SEEK_END)
        if stream.tell() == 0:
            stream.write(b"0")
            stream.flush()
        stream.seek(0)
        try:
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(stream.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            raise ValueError("Another resume process is using this checkpoint") from exc
        try:
            yield
        finally:
            stream.seek(0)
            if os.name == "nt":
                msvcrt.locking(stream.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(stream.fileno(), fcntl.LOCK_UN)


def refresh_summary(records, path, grouping):
    """Rebuild derived CSV atomically; raw checkpoint records are never rewritten."""
    temporary = path.with_name(f".{path.name}.{uuid.uuid4().hex}.tmp")
    try:
        write_summary(summarize(records, grouping), temporary)
        temporary.replace(path)
    finally:
        if temporary.exists():
            temporary.unlink()


def resume_coursework(baseline, *, data="all", repeats=1, seed=None, time_limit_s=None,
                      baseline_only=False, dry_run=False, isolated=False, continue_on_error=False,
                      repair=False):
    import psutil

    baseline = Path(baseline).resolve()
    with nullcontext() if dry_run else checkpoint_lock(baseline):
        report = audit_coursework(baseline, data=data, repeats=repeats, seed=seed, time_limit_s=time_limit_s,
                                  allow_solver_errors=continue_on_error or repair)
        own_tree = {os.getpid(), *(parent.pid for parent in psutil.Process().parents())}
        state = process_state(report, exclude_pids=own_tree)
        if not dry_run and state["producer_detected"]:
            raise ValueError("A producer is already writing this checkpoint; do not start another run")
        if not report["ok"]:
            raise ValueError("Checkpoint audit failed:\n" + "\n".join(report["issues"]))
        if report["partial_final_lines"]:
            raise ValueError("Checkpoint has an unfinished final line. Repair it before resuming; no records were changed")
        settings = report["settings"]
        groups = [("baseline", BASELINE_METHODS)]
        if not baseline_only:
            groups.append(("extended", COURSEWORK_13_EXTENSIONS))
        for number, (phase, methods) in enumerate(groups, 1):
            counts = report["phases"][phase]
            print(f"Phase {number}/{len(groups)}: {phase}; skip {counts['completed']} completed, run {counts['remaining']} missing", flush=True)
        print(f"Settings preserved: seed={settings['seed']}, repeats={repeats}, time-limit={settings['time_limit_s']:g}s, workers=1", flush=True)
        if isolated:
            print("Each solver runs in a separate process; model building has no timeout.", flush=True)
        if continue_on_error:
            print("Solver failures remain ERROR records; other jobs and the extension phase will still be attempted.", flush=True)
        if dry_run:
            if repair:
                from bcp_bench.recovery import repair_checkpoint
                for phase, _ in groups:
                    path = Path(report["phases"][phase]["path"])
                    if path.is_file():
                        repair_checkpoint(path, data=data, dry_run=True)
            print("Dry run: no solver calls and no checkpoint changes.", flush=True)
            return 0
        total_errors = 0
        for phase, methods in groups:
            path = Path(report["phases"][phase]["path"])
            old_rows, _, _ = read_snapshot(path)
            completed = {(row["instance_id"], row["method"], row["repeat"]) for _, row in old_rows}
            if report["phases"][phase]["remaining"]:
                # A valid last JSON record may have no terminating newline after a crash.
                if path.exists() and path.stat().st_size:
                    with path.open("rb+") as stream:
                        stream.seek(-1, os.SEEK_END)
                        if stream.read(1) != b"\n":
                            stream.seek(0, os.SEEK_END)
                            stream.write(b"\n")
                errors = 0
                for row in run_benchmark(data, path, methods=list(methods), repeats=repeats,
                                         time_limit_s=settings["time_limit_s"], seed=settings["seed"],
                                         num_workers=1, append=path.exists(), skip_jobs=completed,
                                         isolate_solvers=isolated):
                    print(f"{row['instance_id']} {row['method']} repeat={row['repeat']} "
                          f"{row['status']} objective={row['objective']} wall={row['wall_time_s']:.4f}s {row['message']}", flush=True)
                    errors += row["status"] == "ERROR"
            else:
                errors = 0
            if repair:
                from bcp_bench.recovery import repair_checkpoint
                repair_checkpoint(path, data=data)
            records = load_records([path])
            errors = sum(row["status"] == "ERROR" for row in records)
            total_errors += errors
            for grouping, suffix in (("method", "methods"), ("instance", "instances")):
                output = ROOT / "results/summary" / f"{path.stem}-{suffix}.csv"
                refresh_summary(records, output, grouping)
                print(f"Summary: {output}", flush=True)
            print(f"Completed {phase}: {len(records)} records in {path}", flush=True)
            if errors and not continue_on_error:
                print("Solver ERROR records were saved. Remaining phases were not started.", flush=True)
                return 1
        if total_errors:
            print(f"All requested phases attempted; {total_errors} ERROR records remain and need review.", flush=True)
        return int(total_errors > 0)


def finalize_full(baseline):
    """Publish a complete verified run; retain the previous seed's full dataset."""
    import hashlib
    import json
    from check_full_results import check
    from build_full_report import main as build_report

    baseline = Path(baseline).resolve()
    with checkpoint_lock(baseline):
        audit = audit_coursework(baseline)
        if not audit["ok"] or audit["partial_final_lines"] or audit["totals"]["remaining"]:
            raise ValueError("Cannot finalize an incomplete or invalid experiment")
        paths = [Path(audit["phases"][phase]["path"]) for phase in ("baseline", "extended")]
        digests = {p: hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
        rows = load_records(paths)
        stem = baseline.stem.removesuffix("-baseline")
        output = baseline.with_name(stem + "-full.jsonl")
        temporary = output.with_name(f".{output.name}.{uuid.uuid4().hex}.tmp")
        try:
            with temporary.open("x", encoding="utf-8", newline="\n") as stream:
                for row in rows:
                    stream.write(json.dumps({**row, "experiment_id": stem}, ensure_ascii=False, allow_nan=False) + "\n")
            check(temporary, seed=audit["settings"]["seed"], time_limit_s=audit["settings"]["time_limit_s"])
            if any(hashlib.sha256(p.read_bytes()).hexdigest() != digest for p, digest in digests.items()):
                raise ValueError("Checkpoint changed while finalizing")
            temporary.replace(output)
        finally:
            if temporary.exists():
                temporary.unlink()
        build_report(["--input", str(output)])
        print(f"FULL COMPLETE: {output}; all {len(rows)} jobs validated; summaries/diagnostics/log saved.", flush=True)
    return output


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", type=Path, required=True, help="Existing *-baseline.jsonl checkpoint")
    parser.add_argument("--data", default="all")
    parser.add_argument("--repeats", type=int, default=1, help="Original repeat count; default 1")
    parser.add_argument("--seed", type=int, help="Infer original seed from checkpoint if omitted")
    parser.add_argument("--time-limit", type=float, help="Infer original budget from checkpoint if omitted")
    parser.add_argument("--baseline-only", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--isolated", action="store_true", help="Run each solver in a child process to contain native crashes")
    parser.add_argument("--continue-on-error", action="store_true", help="Keep ERROR rows and attempt other jobs, including extensions; still exit 1 if errors remain")
    parser.add_argument("--repair", action="store_true", help="Remeasure ERROR/sleep-contaminated jobs; native SAT crashes use MiniSat22 Linux")
    parser.add_argument("--finalize", action="store_true", help="After completion, save a verified full JSONL with summaries and diagnostics")
    args = parser.parse_args(argv)
    if args.finalize and (args.baseline_only or args.data != "all" or args.repeats != 1):
        parser.error("--finalize requires the full all/13-method/one-repeat experiment")
    try:
        with nullcontext() if args.dry_run else keep_awake():
            code = resume_coursework(args.baseline, data=args.data, repeats=args.repeats, seed=args.seed,
                                     time_limit_s=args.time_limit, baseline_only=args.baseline_only, dry_run=args.dry_run,
                                     isolated=args.isolated or args.repair, continue_on_error=args.continue_on_error or args.repair,
                                     repair=args.repair)
            if code == 0 and args.finalize and not args.dry_run:
                finalize_full(args.baseline)
            return code
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    raise SystemExit(main())
