"""Audit partial coursework checkpoints without changing or resuming a run."""

import hashlib
import json
from collections import Counter, defaultdict
from dataclasses import fields
from datetime import datetime, timedelta, timezone
from pathlib import Path
from statistics import fmean

from .benchmark import BASELINE_METHODS, COURSEWORK_13_EXTENSIONS, METHODS, validate_settings
from .datasets import discover_instances
from .solution_validator import validate_coloring
from .solvers.result_types import SolverResult
from .weighted_graph import load_graph


def read_snapshot(path):
    """Only an unfinished final line may be ignored while a writer is active."""
    path = Path(path)
    if not path.exists():
        return [], [], False
    raw = path.read_text(encoding="utf-8-sig")
    lines = raw.splitlines()
    records, errors = [], []
    partial = False
    for number, line in enumerate(lines, 1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
            if not isinstance(row, dict):
                raise ValueError("Record must be an object")
            records.append((number, row))
        except (ValueError, TypeError) as exc:
            if number == len(lines) and not raw.endswith("\n"):
                partial = True
            else:
                errors.append(f"{path.name}:{number}: {exc}")
    return records, errors, partial


def audit_coursework(baseline, *, extended=None, data="all", repeats=1, seed=None,
                     time_limit_s=None, now=None, allow_solver_errors=False):
    baseline = Path(baseline).resolve()
    if not baseline.is_file():
        raise ValueError(f"Baseline checkpoint does not exist: {baseline}")
    if extended is None:
        if not baseline.stem.endswith("-baseline"):
            raise ValueError("Use a *-baseline.jsonl file or specify --extended")
        extended = baseline.with_name(baseline.stem[:-len("-baseline")] + "-extended.jsonl")
    paths = {"baseline": baseline, "extended": Path(extended).resolve()}
    snapshots = {phase: read_snapshot(path) for phase, path in paths.items()}
    all_rows = [row for records, _, _ in snapshots.values() for _, row in records]
    if not all_rows and (seed is None or time_limit_s is None):
        raise ValueError("Empty checkpoint: provide --seed and --time-limit")
    if seed is None:
        candidates = {row["seed"] - row["repeat"] for row in all_rows}
        if len(candidates) != 1:
            raise ValueError("Mixed seed settings; specify --seed to audit mismatches")
        seed = candidates.pop()
    if time_limit_s is None:
        candidates = {row["time_limit_s"] for row in all_rows}
        if len(candidates) != 1:
            raise ValueError("Mixed time limits; specify --time-limit to audit mismatches")
        time_limit_s = candidates.pop()
    validate_settings(None, repeats, time_limit_s, seed, 1)
    graphs, graph_paths, checksums = {}, {}, {}
    for path in discover_instances(data):
        graph = load_graph(path)
        if graph.id in graphs:
            raise ValueError(f"Duplicate instance ID: {graph.id}")
        graphs[graph.id], graph_paths[graph.id] = graph, str(path.resolve())
        checksums[graph.id] = hashlib.sha256(path.read_bytes()).hexdigest()

    methods = {"baseline": BASELINE_METHODS, "extended": COURSEWORK_13_EXTENSIONS}
    result_fields = {field.name for field in fields(SolverResult)}
    report = {"settings": {"seed": seed, "repeats": repeats, "time_limit_s": time_limit_s,
                            "workers": 1, "instances": len(graphs), "configurations": 13},
              "phases": {}, "issues": [], "solver_errors": [], "partial_final_lines": [], "validations": 0}
    valid_rows = []
    for phase, (records, parse_errors, partial) in snapshots.items():
        report["issues"].extend(parse_errors)
        if partial:
            report["partial_final_lines"].append(str(paths[phase]))
        expected = [(identity, method, repeat) for identity in graphs
                    for repeat in range(repeats) for method in methods[phase]]
        expected_set = set(expected)
        seen, valid, unexpected, duplicates = set(), set(), [], []
        statuses = Counter()
        for line, row in records:
            label = f"{paths[phase].name}:{line}"
            key = (row.get("instance_id"), row.get("method"), row.get("repeat"))
            if key not in expected_set:
                unexpected.append(list(key))
                report["issues"].append(f"{label}: unexpected instance/method/repeat {key}")
                continue
            if key in seen:
                duplicates.append(list(key))
                report["issues"].append(f"{label}: duplicate job {key}, including across run_ids")
                continue
            seen.add(key)
            try:
                for required in ("run_id", "status", "started_at_utc", "wall_time_s", "build_time_s", "solve_time_s"):
                    if row.get(required) is None:
                        raise ValueError(f"Missing {required}")
                if row.get("seed") != seed + key[2] or row.get("time_limit_s") != time_limit_s or row.get("num_workers") != 1:
                    raise ValueError("Seed/time-limit/workers do not match the requested experiment")
                if row.get("instance_sha256") != checksums[key[0]]:
                    raise ValueError("Instance checksum does not match the current dataset")
                values = {key: value for key, value in row.items() if key in result_fields}
                if values.get("coloring") is not None:
                    values["coloring"] = {int(vertex): color for vertex, color in values["coloring"].items()}
                    if len(values["coloring"]) != len(row["coloring"]):
                        raise ValueError("Coloring contains duplicate vertex indices")
                result = SolverResult(**values)
                spec = METHODS[key[1]]
                if spec.encoding:
                    config = row.get("sat_configuration", {})
                    if (config.get("encoding"), config.get("search_strategy"), config.get("incremental")) != (
                            spec.encoding, spec.search_strategy, spec.module == "sat_incremental"):
                        raise ValueError("SAT configuration metadata does not match the method")
                if result.coloring is not None:
                    validate_coloring(graphs[key[0]], result.coloring, result.objective)
                    if row.get("validated") is not True:
                        raise ValueError("A stored incumbent is not marked validated")
                    report["validations"] += 1
                if result.status == "INFEASIBLE":
                    raise ValueError("Unrestricted BCP cannot be infeasible")
                started = datetime.fromisoformat(row["started_at_utc"])
                if started.tzinfo is None:
                    raise ValueError("started_at_utc must include timezone")
                valid.add(key)
                statuses[result.status.value] += 1
                valid_rows.append(row)
                if result.status == "ERROR":
                    issue = f"{label}: solver ERROR: {row.get('message', '')}"
                    report["solver_errors"].append(issue)
                    if not allow_solver_errors:
                        report["issues"].append(issue)
            except (ValueError, TypeError, KeyError, AttributeError) as exc:
                report["issues"].append(f"{label}: {exc}")
        last_index = max((index for index, key in enumerate(expected) if key in valid), default=-1)
        pending = [key for key in expected if key not in valid]
        holes = [key for key in expected[:last_index] if key not in valid] if last_index >= 0 else []
        if holes:
            report["issues"].append(f"{phase}: {len(holes)} missing/invalid earlier jobs before later completed jobs")
        report["phases"][phase] = {
            "path": str(paths[phase]), "file_exists": paths[phase].exists(),
            "records": len(records), "expected": len(expected), "completed": len(valid),
            "remaining": len(pending), "statuses": dict(statuses),
            "unexpected": unexpected, "duplicates": duplicates, "holes": [list(key) for key in holes],
            "missing": [{"instance_id": key[0], "method": key[1], "repeat": key[2],
                         "instance_path": graph_paths[key[0]]} for key in pending],
            "completed_instances": sum(all((identity, method, repeat) in valid
                                           for repeat in range(repeats) for method in methods[phase])
                                       for identity in graphs)}

    by_instance = defaultdict(list)
    for row in valid_rows:
        by_instance[row["instance_id"]].append(row)
    for identity, rows in by_instance.items():
        incumbents = [row["objective"] for row in rows if row.get("objective") is not None]
        optima = {row["objective"] for row in rows if row["status"] == "OPTIMAL"}
        bounds = [row["best_bound"] for row in rows if row.get("best_bound") is not None]
        if len(optima) > 1 or (incumbents and optima and min(incumbents) < next(iter(optima))):
            report["issues"].append(f"{identity}: inconsistent optimal objectives across methods")
        if incumbents and bounds and max(bounds) > min(incumbents) + 1e-6:
            report["issues"].append(f"{identity}: a lower bound exceeds another method's feasible objective")
    first_phase = report["phases"]["baseline"]
    if report["phases"]["extended"]["records"] and first_phase["remaining"]:
        report["issues"].append("Extended phase has records before the baseline phase is complete")
    now = now or datetime.now(timezone.utc)
    durations = [row["wall_time_s"] for row in valid_rows]
    finishes = [datetime.fromisoformat(row["started_at_utc"]) + timedelta(seconds=row["wall_time_s"])
                for row in valid_rows]
    mean = fmean(durations) if durations else None
    report["timing"] = {"checked_at_utc": now.isoformat(),
        "last_finished_utc": max(finishes).isoformat() if finishes else None,
        "idle_since_last_result_s": max(0, (now - max(finishes)).total_seconds()) if finishes else None,
        "recorded_wall_s": sum(durations), "recorded_build_s": sum(row["build_time_s"] for row in valid_rows),
        "recorded_solve_s": sum(row["solve_time_s"] for row in valid_rows),
        "observed_mean_wall_s": mean,
        "note": "Historical extrapolation is a reference, not a deadline. Remaining graphs and unseen methods may be harder; build time is not capped."}
    for phase, counts in report["phases"].items():
        phase_rows = [row for row in valid_rows if row["method"] in methods[phase]]
        phase_mean = fmean(row["wall_time_s"] for row in phase_rows) if phase_rows else mean
        counts["search_budget_remaining_s"] = counts["remaining"] * time_limit_s
        counts["historical_reference_remaining_s"] = counts["remaining"] * phase_mean if phase_mean is not None else None
        counts["reference_uses_other_phase"] = not bool(phase_rows)
    report["slowest"] = [{key: row.get(key) for key in ("instance_id", "method", "wall_time_s", "build_time_s", "solve_time_s")}
                         for row in sorted(valid_rows, key=lambda row: row["wall_time_s"], reverse=True)[:5]]
    report["totals"] = {key: sum(phase[key] for phase in report["phases"].values())
                        for key in ("records", "expected", "completed", "remaining", "search_budget_remaining_s")}
    report["totals"]["historical_reference_remaining_s"] = (
        sum(phase["historical_reference_remaining_s"] for phase in report["phases"].values()) if mean is not None else None)
    report["ok"] = not report["issues"]
    return report


def process_state(report, *, exclude_pids=()):
    """Match only producers writing these exact checkpoint paths, not other runs."""
    import psutil

    targets = {Path(phase["path"]).resolve() for phase in report["phases"].values()}
    matches = []
    for process in psutil.process_iter(["pid", "cmdline", "memory_info"]):
        try:
            if process.pid in exclude_pids:
                continue
            command = process.info["cmdline"] or []
            scripts = {Path(arg).name for arg in command}
            if "run_benchmark.py" in scripts and "--output" in command:
                output = Path(command[command.index("--output") + 1])
            elif "resume_coursework_13.py" in scripts and "--baseline" in command and "--dry-run" not in command:
                output = Path(command[command.index("--baseline") + 1])
            else:
                continue
            if not output.is_absolute():
                output = Path(process.cwd()) / output
            if output.resolve() in targets:
                matches.append({"pid": process.pid, "rss_bytes": process.info["memory_info"].rss})
        except (psutil.Error, OSError, ValueError, IndexError):
            continue
    return {"producer_detected": bool(matches), "processes": matches,
            "last_boot_utc": datetime.fromtimestamp(psutil.boot_time(), timezone.utc).isoformat()}
