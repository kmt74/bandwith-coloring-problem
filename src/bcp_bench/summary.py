"""Auditable JSONL aggregation; every attempted run stays in the denominator."""

import csv
import json
import math
import re
from collections import Counter, defaultdict
from pathlib import Path
from statistics import fmean

from .solvers.result_types import SolverStatus


def load_records(paths):
    records = []
    seen = set()
    for path in paths:
        with Path(path).open(encoding="utf-8-sig") as stream:
            for line_number, line in enumerate(stream, 1):
                if not line.strip():
                    continue
                try:
                    row = json.loads(line)
                    SolverStatus(row["status"])
                    for key in ("run_id", "instance_id", "method", "repeat", "wall_time_s"):
                        if key not in row:
                            raise ValueError(f"Missing {key}")
                    for name in ("wall_time_s", "build_time_s", "solve_time_s", "objective", "best_bound", "peak_rss_bytes", "num_sat_calls"):
                        value = row.get(name)
                        if value is not None and (type(value) not in (int, float) or not math.isfinite(value) or value < 0):
                            raise ValueError(f"Invalid numeric field {name}")
                    if row["status"] in ("OPTIMAL", "FEASIBLE") and row.get("objective") is None:
                        raise ValueError("Solved status requires an objective")
                    if row.get("objective") is not None and row.get("validated") is not True:
                        raise ValueError("An objective must be independently validated")
                    identity = (row["run_id"], row["instance_id"], row["method"], row["repeat"])
                    if identity in seen:
                        raise ValueError(f"Duplicate run record: {identity}")
                    seen.add(identity)
                except (ValueError, KeyError, TypeError) as exc:
                    raise ValueError(f"{path}:{line_number}: {exc}") from exc
                records.append(row)
    if not records:
        raise ValueError("No result records found")
    return records


def instance_class(instance_id):
    match = re.fullmatch(r"GEOM\d+([ab]?)", instance_id)
    if match:
        return "GEOM" + match.group(1)
    if re.fullmatch(r"ER_n\d+_p[\d.]+_w\d+_s\d+", instance_id):
        return "synthetic_erdos_renyi"
    if re.fullmatch(r"c\d+_\d+_d\d+", instance_id):
        return "real_world_mscap"
    return "other"


def summarize(records, group_by="method"):
    if group_by not in ("method", "instance", "class"):
        raise ValueError("group_by must be method, instance or class")
    groups = defaultdict(list)
    for row in records:
        extra = row["instance_id"] if group_by == "instance" else instance_class(row["instance_id"])
        key = (row["method"],) if group_by == "method" else (extra, row["method"])
        groups[key].append(row)
    summaries = []
    for key, rows in sorted(groups.items()):
        counts = Counter(row["status"] for row in rows)
        errors = Counter(row.get("error_kind") or "UNSPECIFIED" for row in rows if row["status"] == "ERROR")
        solved = [row for row in rows if row.get("objective") is not None and row.get("validated") is True]
        nonerrors = [row for row in rows if row["status"] != "ERROR"]

        def mean(field, subset):
            values = [row[field] for row in subset if row.get(field) is not None]
            return fmean(values) if values else None

        result = {"method": key[-1], "total": len(rows),
                  **{status.value.lower(): counts[status.value] for status in SolverStatus},
                  "with_incumbent": len(solved), "proof_rate": counts["OPTIMAL"] / len(rows),
                  "nonerror_runs": len(nonerrors), "mean_objective_with_incumbent": mean("objective", solved),
                  "mean_best_bound_nonerror": mean("best_bound", nonerrors),
                  "mean_wall_time_all_s": mean("wall_time_s", rows),
                  "mean_wall_time_nonerror_s": mean("wall_time_s", nonerrors),
                  "mean_build_time_nonerror_s": mean("build_time_s", nonerrors),
                  "mean_solve_time_nonerror_s": mean("solve_time_s", nonerrors),
                  "mean_num_variables_nonerror": mean("num_variables", nonerrors),
                  "mean_num_constraints_nonerror": mean("num_constraints", nonerrors),
                  "mean_num_clauses_nonerror": mean("num_clauses", nonerrors),
                  "mean_num_sat_calls_nonerror": mean("num_sat_calls", nonerrors),
                  "mean_peak_rss_bytes": mean("peak_rss_bytes", rows),
                  "error_kinds": json.dumps(dict(sorted(errors.items())), sort_keys=True)}
        if group_by != "method":
            result = {"instance_id" if group_by == "instance" else "instance_class": key[0], **result}
        summaries.append(result)
    return summaries


def write_summary(rows, output):
    path = Path(output)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
