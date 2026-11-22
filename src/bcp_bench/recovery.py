"""Remeasure failed or suspend-contaminated jobs without changing their settings."""

from datetime import datetime, timedelta, timezone
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import uuid

from .benchmark import run_benchmark
from .datasets import discover_instances
from .result_audit import history, verify
from .summary import load_records
from .weighted_graph import load_graph

ROOT = Path(__file__).resolve().parents[2]
IMAGE = "bcp-minisat22:1.9.dev21"


def intervals_from_events(events, until):
    """Pair suspend/resume events, including contiguous Modern Standby transitions."""
    intervals, entered = [], None
    for event in sorted(events, key=lambda r: r["utc"]):
        stamp = datetime.fromisoformat(event["utc"].replace("Z", "+00:00"))
        if event["id"] in (42, 506) and entered is None:
            entered = stamp
        elif event["id"] in (107, 507) and entered is not None:
            intervals.append((entered, stamp))
            entered = None
    if entered is not None:
        intervals.append((entered, until))
    return intervals


def standby_intervals(rows):
    if os.name != "nt" or not rows:
        return []
    earliest = min(datetime.fromisoformat(r["started_at_utc"]) for r in rows) - timedelta(days=1)
    until = datetime.now(timezone.utc)
    command = f"""
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$events = @(Get-WinEvent -FilterHashtable @{{LogName='System'; ProviderName='Microsoft-Windows-Kernel-Power'; Id=42,107,506,507; StartTime=([DateTimeOffset]::Parse('{earliest.isoformat()}').LocalDateTime)}} -ErrorAction SilentlyContinue | ForEach-Object {{
    [pscustomobject]@{{id=$_.Id; utc=$_.TimeCreated.ToUniversalTime().ToString('o')}}
}})
ConvertTo-Json -InputObject $events -Compress
"""
    result = subprocess.run([shutil.which("pwsh") or "powershell", "-NoProfile", "-Command", command],
                            capture_output=True, text=True, encoding="utf-8-sig", timeout=30, check=True)
    events = json.loads(result.stdout.strip() or "[]")
    return intervals_from_events(events, until)


def contamination(row, intervals):
    start = datetime.fromisoformat(row["started_at_utc"])
    end = start + timedelta(seconds=row["wall_time_s"])
    overlaps = [{"entered_utc": left.isoformat(), "resumed_utc": right.isoformat(),
                 "overlap_s": (min(end, right) - max(start, left)).total_seconds()}
                for left, right in intervals if max(start, left) < min(end, right)]
    reasons = []
    if row["status"] == "ERROR":
        reasons.append("solver_error")
    if overlaps:
        reasons.append("system_standby_contaminated_timing")
    if row["solve_time_s"] > row["time_limit_s"] + 30:
        reasons.append("search_budget_outlier")
    return reasons, overlaps


def replace_checkpoint(path, rows, digest):
    """Only replace a closed, unchanged checkpoint; keep all other logical jobs."""
    path = Path(path)
    temporary = path.with_name(f".{path.name}.{uuid.uuid4().hex}.tmp")
    try:
        with temporary.open("x", encoding="utf-8", newline="\n") as stream:
            for row in rows:
                stream.write(json.dumps(row, ensure_ascii=False, allow_nan=False) + "\n")
        load_records([temporary])
        if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError("Checkpoint changed during repair; refusing to overwrite it")
        temporary.replace(path)
    finally:
        if temporary.exists():
            temporary.unlink()


def docker_job(old, graph_path, output):
    """Use the same MiniSat22/PySAT release on Linux and record its actual environment."""
    subprocess.run(["docker", "info", "--format", "{{.ServerVersion}}"], check=True,
                   stdout=subprocess.DEVNULL, timeout=30)
    if subprocess.run(["docker", "image", "inspect", IMAGE], capture_output=True, timeout=30).returncode:
        subprocess.run(["docker", "build", "-t", IMAGE, str(ROOT / "docker/minisat22")], check=True)
    code = """import sys
from bcp_bench.benchmark import run_benchmark
for row in run_benchmark(sys.argv[1], sys.argv[2], methods=[sys.argv[3]],
    time_limit_s=float(sys.argv[4]), seed=int(sys.argv[5]), num_workers=1,
    isolate_solvers=True, sat_backend='m22'):
    print(row['instance_id'], row['method'], row['status'], row['objective'], flush=True)
"""
    container = "bcp-recovery-" + uuid.uuid4().hex[:12]
    command = ["docker", "run", "--rm", "--init", "--name", container,
        "--mount", f"type=bind,source={ROOT},target=/workspace", "--entrypoint", "python", IMAGE,
        "-u", "-c", code, "/workspace/" + graph_path.relative_to(ROOT).as_posix(),
        "/workspace/" + output.relative_to(ROOT).as_posix(), old["method"],
        str(old["time_limit_s"]), str(old["seed"])]
    try:
        subprocess.run(command, check=True)
    except BaseException:
        subprocess.run(["docker", "kill", container], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        raise
    row, = load_records([output])
    return row


def recovered_row(old, new, graph_path, reasons, overlaps, failures):
    new = dict(new)
    new["repeat"] = old["repeat"]
    for field in ("seed", "time_limit_s", "num_workers", "instance_sha256"):
        if new.get(field) != old.get(field):
            raise ValueError(f"Rerun changed {field}")
    for field in ("encoding", "search_strategy", "incremental", "backend", "symmetry_breaking"):
        if new.get("sat_configuration", {}).get(field) != old.get("sat_configuration", {}).get(field):
            raise ValueError(f"Rerun changed SAT {field}")
    # Validate the coloring, bounds, result contract, checksum and immutable settings.
    verify([{**new, "instance_path": str(graph_path)}], [old])
    if new["solve_time_s"] > new["time_limit_s"] + 30:
        raise ValueError("Rerun still exceeds its search budget tolerance")
    previous = history(old)
    previous.pop("recovery_history", None)
    new["recovery_history"] = [*old.get("recovery_history", []), previous, *failures]
    new["recovery_reason"] = reasons[0]
    new["recovery_timing_evidence"] = {"reasons": reasons, "standby_intervals": overlaps,
                                      "action": "Measured again; original timings were not edited or truncated"}
    first = new["recovery_history"][0]
    if new["environment"]["os"] != first["environment"]["os"]:
        if new["environment"]["packages"]["python-sat"] != first["environment"]["packages"]["python-sat"]:
            raise ValueError("Linux rerun must use the original PySAT version")
        new["recovery_reason"] = "minisat22_linux_rerun"
        new["recovery_environment_change"] = {"original": first["environment"]["os"],
            "actual": new["environment"]["os"], "docker_image": IMAGE,
            "reason": "Windows native SAT crash; measured again with MiniSat22 on Linux",
            "runtime_comparison_caveat": "Different OS/container; exclude this graph from the paired Windows runtime cohort."}
    return new


def repair_checkpoint(path, *, data="all", dry_run=False):
    path = Path(path)
    rows = load_records([path])
    intervals = standby_intervals(rows)
    selected = []
    for i, row in enumerate(rows):
        reasons, overlaps = contamination(row, intervals)
        if reasons:
            selected.append((i, reasons, overlaps))
    print(f"REPAIR PLAN {path.name}: {len(selected)} affected jobs; all other {len(rows)-len(selected)} records retained.", flush=True)
    for i, reasons, overlaps in selected:
        old = rows[i]
        print(f"  REPAIR {old['instance_id']} {old['method']} reasons={','.join(reasons)} "
              f"standby_overlap={sum(r['overlap_s'] for r in overlaps):.3f}s", flush=True)
    if dry_run or not selected:
        return len(selected)
    graphs = {load_graph(p).id: p.resolve() for p in discover_instances(data)}
    directory = ROOT / "results/diagnostics" / (path.stem + "-repairs")
    directory.mkdir(parents=True, exist_ok=True)
    original_snapshot = directory / "original-checkpoint.jsonl"
    if not original_snapshot.exists():
        shutil.copy2(path, original_snapshot)
    failed_jobs = []
    for i, reasons, overlaps in selected:
        old = rows[i]
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        failures = []
        linux = old["method"].startswith("sat-") and old.get("error_kind") == "NATIVE_CRASH"
        for attempt in range(1, 3):
            output = directory / f"{old['instance_id']}-{old['method']}-{uuid.uuid4().hex[:8]}.jsonl"
            print(f"REPAIR START {old['instance_id']} {old['method']} attempt={attempt} runtime={'Linux' if linux else 'Windows'}", flush=True)
            if linux:
                new = docker_job(old, graphs[old["instance_id"]], output)
            else:
                new, = run_benchmark(graphs[old["instance_id"]], output, methods=[old["method"]],
                    time_limit_s=old["time_limit_s"], seed=old["seed"], num_workers=old["num_workers"],
                    isolate_solvers=True, sat_backend="m22")
            print(f"REPAIR RESULT {new['instance_id']} {new['method']} {new['status']} objective={new['objective']} "
                  f"build={new['build_time_s']:.3f}s solve={new['solve_time_s']:.3f}s wall={new['wall_time_s']:.3f}s", flush=True)
            if not contamination(new, standby_intervals([new]))[0]:
                rows[i] = recovered_row(old, new, graphs[old["instance_id"]], reasons, overlaps, failures)
                replace_checkpoint(path, rows, digest)
                break
            failures.append(history(new))
            if new["method"].startswith("sat-") and new.get("error_kind") == "NATIVE_CRASH":
                linux = True
        else:
            saved = dict(old)
            prior = history(old)
            prior.pop("recovery_history", None)
            saved["recovery_history"] = [*old.get("recovery_history", []), prior, *failures]
            saved["recovery_reason"] = old.get("recovery_reason", "repair_unresolved")
            # Keep the original measured row; failed retries cannot replace a valid incumbent.
            saved["repair_failed"] = True
            rows[i] = saved
            replace_checkpoint(path, rows, digest)
            failed_jobs.append((old["instance_id"], old["method"]))
    if failed_jobs:
        raise ValueError(f"Could not repair these jobs; source and attempt logs retained: {failed_jobs}")
    print(f"REPAIRED {len(selected)} jobs in {path.name}; prior results retained in recovery_history.", flush=True)
    return len(selected)
