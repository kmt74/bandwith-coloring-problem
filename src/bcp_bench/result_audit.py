"""Validate consolidated results and retain recovery provenance."""

from contextlib import contextmanager
import hashlib
import os
from pathlib import Path

from .solution_validator import validate_coloring
from .solvers.result_types import SolverResult
from .weighted_graph import load_graph


@contextmanager
def keep_awake():
    if os.name != "nt":
        yield
        return
    import ctypes

    # Keep the display awake too: display-off can initiate Modern Standby.
    # This is scoped to this thread and is restored when the run finishes.
    previous = ctypes.windll.kernel32.SetThreadExecutionState(0x80000003)
    if not previous:
        raise OSError("Could not prevent system sleep during reruns")
    try:
        yield
    finally:
        ctypes.windll.kernel32.SetThreadExecutionState(previous)


def history(row):
    saved = dict(row)
    log_path = row.get("execution", {}).get("diagnostic_log")
    if not log_path and "; log: " in row.get("message", ""):
        log_path = row["message"].rsplit("; log: ", 1)[1]
    if log_path and Path(log_path).is_file():
        field = "native_diagnostic_text" if row.get("error_kind") == "NATIVE_CRASH" else "diagnostic_text"
        saved[field] = Path(log_path).read_text(encoding="utf-8", errors="replace")
    return saved


def verify(rows, originals, *, recovery_backend=None):
    expected = {(r["instance_id"], r["method"], r["repeat"]): r for r in originals}
    seen = set()
    graphs = {}
    by_instance = {}
    for row in rows:
        key = (row["instance_id"], row["method"], row["repeat"])
        if key not in expected or key in seen:
            raise ValueError(f"Unexpected or duplicate job: {key}")
        seen.add(key)
        old = expected[key]
        for field in ("seed", "time_limit_s", "num_workers", "instance_sha256"):
            if row.get(field) != old.get(field):
                raise ValueError(f"Changed {field}: {key}")
        for field in ("encoding", "search_strategy", "incremental", "backend", "symmetry_breaking"):
            if row.get("sat_configuration", {}).get(field) != old.get("sat_configuration", {}).get(field):
                if (field == "backend" and old["status"] == "ERROR" and recovery_backend is not None
                        and row.get("sat_configuration", {}).get(field) == recovery_backend
                        and row.get("recovery_reason") == "native_crash"):
                    continue
                raise ValueError(f"Changed SAT {field}: {key}")
        path = Path(row["instance_path"])
        if hashlib.sha256(path.read_bytes()).hexdigest() != row["instance_sha256"]:
            raise ValueError(f"Changed graph: {key}")
        graph = graphs.setdefault(row["instance_id"], load_graph(path))
        if row["status"] == "ERROR" or row.get("validated") is not True:
            raise ValueError(f"Unresolved failed job: {key}")
        coloring = {int(v): c for v, c in row["coloring"].items()}
        from dataclasses import fields

        result_fields = {field.name for field in fields(SolverResult)}
        values = {k: v for k, v in row.items() if k in result_fields}
        values["coloring"] = coloring
        SolverResult(**values)
        validate_coloring(graph, coloring, row["objective"])
        by_instance.setdefault(row["instance_id"], []).append(row)
    if seen != set(expected):
        raise ValueError("The consolidated experiment is incomplete")
    for identity, group in by_instance.items():
        optima = {r["objective"] for r in group if r["status"] == "OPTIMAL"}
        if len(optima) > 1 or (optima and min(r["objective"] for r in group) < next(iter(optima))):
            raise ValueError(f"Inconsistent optimum: {identity}")
        if max(r.get("best_bound") or 0 for r in group) > min(r["objective"] for r in group) + 1e-6:
            raise ValueError(f"Inconsistent bound: {identity}")
