"""Sequential, deterministic benchmark orchestration with independent validation."""

from __future__ import annotations

import hashlib
import importlib
import json
import math
import time
import uuid
from dataclasses import dataclass, replace
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Iterator

from .color_bounds import compute_bounds
from .environment import environment_metadata
from .solution_validator import validate_coloring
from .solvers.result_types import SolverResult, SolverStatus
from .weighted_graph import WeightedGraph, load_graph


@dataclass(frozen=True)
class SolverSpec:
    module: str
    function: str
    encoding: str | None = None
    search_strategy: str | None = None


# Adapters implement the listed function and the same keyword arguments
# as CP-SAT (plus encoding and search_strategy for SAT). The four original
# method IDs retain their descending-search meaning; binary methods add a suffix.
METHODS = {}
for _encoding in ("pairwise", "sequential", "order", "hybrid"):
    for _reuse in ("repeated", "incremental"):
        for _strategy in ("descending", "binary"):
            _name = f"sat-{_encoding}-{_reuse}" + ("-binary" if _strategy == "binary" else "")
            METHODS[_name] = SolverSpec(f"sat_{_reuse}", f"solve_bcp_sat_{_reuse}",
                                       _encoding, _strategy)
METHODS.update({
    "cplex-cp": SolverSpec("cplex_cp", "solve_bcp_cplex_cp"),
    "cplex-mip": SolverSpec("cplex_mip", "solve_bcp_cplex_mip"),
    "gurobi-mip": SolverSpec("gurobi_mip", "solve_bcp_gurobi"),
    "cp-sat": SolverSpec("ortools_cp_sat", "solve_bcp_ortools"),
})


def discover_instances(data: str | Path) -> list[Path]:
    """Accept one instance or a flat directory; manifest.json is not an instance."""
    path = Path(data)
    if path.is_file():
        paths = [path]
    elif path.is_dir():
        paths = sorted(p for p in path.glob("*.json") if p.name != "manifest.json")
    else:
        raise ValueError(f"Data path does not exist: {path}")
    if not paths:
        raise ValueError(f"No JSON instances in {path}")
    return paths


def _invoke(method: str, graph: WeightedGraph, **kwargs) -> SolverResult:
    spec = METHODS[method]
    module = importlib.import_module(f"bcp_bench.solvers.{spec.module}")
    solver = getattr(module, spec.function, None)
    if not callable(solver):
        raise NotImplementedError(f"{method}: {spec.module}.{spec.function} is not implemented")
    if spec.encoding:
        kwargs["encoding"] = spec.encoding
        kwargs["search_strategy"] = spec.search_strategy
    return solver(graph, **kwargs)


def run_benchmark(
    data: str | Path, output: str | Path, *, methods: list[str] | None = None,
    repeats: int = 1, time_limit_s: float = 60.0, seed: int = 42, num_workers: int = 1,
    append: bool = False, on_result: Callable[[dict], None] | None = None,
) -> Iterator[dict]:
    """Yield and flush each record. Invalid solver output becomes ERROR.

    The time limit is the solver search budget; build and full adapter wall time
    are recorded separately. Repeats use seed+repeat for every configuration.
    Existing output is protected unless append is explicitly requested.
    """
    chosen = list(METHODS) if methods is None else list(methods)
    if not chosen or len(chosen) != len(set(chosen)) or any(m not in METHODS for m in chosen):
        raise ValueError(f"Choose unique methods from: {', '.join(METHODS)}")
    if type(repeats) is not int or repeats < 1 or type(num_workers) is not int or num_workers < 1:
        raise ValueError("repeats and num_workers must be positive integers")
    if type(seed) is not int or not 0 <= seed <= 2**31 - repeats:
        raise ValueError("seed+repeat must fit a nonnegative signed 32-bit integer")
    if isinstance(time_limit_s, bool) or not math.isfinite(time_limit_s) or time_limit_s <= 0:
        raise ValueError("time_limit_s must be finite and positive")
    paths = discover_instances(data)
    # Parse every input before creating output, so input errors cannot look like
    # an incomplete but otherwise successful experimental run.
    instances = [(p, load_graph(p), hashlib.sha256(p.read_bytes()).hexdigest()) for p in paths]
    ids = [graph.id for _, graph, _ in instances]
    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate instance IDs in dataset")
    target = Path(output)
    if target.resolve() in {p.resolve() for p in paths}:
        raise ValueError("Output must not overwrite an input instance")
    target.parent.mkdir(parents=True, exist_ok=True)
    environment = environment_metadata()
    run_id = str(uuid.uuid4())
    with target.open("a" if append else "x", encoding="utf-8", newline="\n") as stream:
        for path, graph, checksum in instances:
            bounds = compute_bounds(graph)
            for repeat in range(repeats):
                for method in chosen:
                    started_at = datetime.now(timezone.utc).isoformat()
                    start = time.perf_counter()
                    validated = None
                    try:
                        raw = _invoke(method, graph, time_limit_s=time_limit_s,
                                      num_workers=num_workers, random_seed=seed + repeat,
                                      upper_bound=bounds.upper_bound)
                        wall_time = time.perf_counter() - start
                        if not isinstance(raw, SolverResult):
                            raise ValueError("Adapter must return the shared SolverResult")
                        # Reconstruct to catch adapters mutating a result after construction.
                        result = replace(raw, wall_time_s=wall_time)
                        if result.coloring is not None:
                            validate_coloring(graph, result.coloring, result.objective)
                            validated = True
                        if result.status == SolverStatus.INFEASIBLE:
                            raise ValueError("Unrestricted BCP cannot be infeasible: a greedy witness exists")
                        if result.status == SolverStatus.OPTIMAL and result.objective > bounds.upper_bound:
                            raise ValueError("Claimed optimum exceeds a known feasible upper bound")
                        if result.best_bound is not None and result.best_bound > bounds.upper_bound + 1e-6:
                            raise ValueError("Claimed lower bound exceeds a known feasible upper bound")
                    except Exception as exc:
                        if isinstance(exc, NotImplementedError):
                            kind = "NOT_IMPLEMENTED"
                        elif isinstance(exc, (ImportError, ModuleNotFoundError)):
                            kind = "ENVIRONMENT"
                        elif "license" in str(exc).lower() or "licence" in str(exc).lower():
                            kind = "LICENSE"
                        elif isinstance(exc, (ValueError, TypeError)):
                            kind = "INVALID_RESULT"
                        else:
                            kind = "SOLVER"
                        validated = False if kind == "INVALID_RESULT" else None
                        result = SolverResult("ERROR", message=f"{type(exc).__name__}: {exc}",
                                              error_kind=kind, wall_time_s=time.perf_counter() - start)
                    provenance = graph.to_dict()
                    record = {"schema_version": 1, "run_id": run_id, "started_at_utc": started_at,
                              "instance_id": graph.id, "instance_path": str(path.resolve()),
                              "instance_sha256": checksum, "vertices": graph.num_vertices,
                              "edges": len(graph.edges), "source": provenance.pop("source"),
                              "method": method, "repeat": repeat, "seed": seed + repeat,
                              "num_workers": num_workers, "time_limit_s": time_limit_s,
                              "initial_lower_bound": bounds.lower_bound,
                              "initial_upper_bound": bounds.upper_bound,
                              "validated": validated, "environment": environment, **result.to_dict()}
                    # Preserve additional provenance without copying the entire graph per run.
                    record["instance_metadata"] = {
                        k: v for k, v in provenance.items() if k not in {"id", "vertices", "edges"}}
                    spec = METHODS[method]
                    if spec.encoding:
                        from .solvers._sat_search import SAT_BACKEND

                        record["sat_configuration"] = {
                            "encoding": spec.encoding, "search_strategy": spec.search_strategy,
                            "incremental": spec.module == "sat_incremental", "backend": SAT_BACKEND,
                            "symmetry_breaking": False}
                    stream.write(json.dumps(record, ensure_ascii=False, allow_nan=False) + "\n")
                    stream.flush()
                    if on_result:
                        on_result(record)
                    yield record
