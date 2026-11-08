"""Input, bounds and status helpers shared by the engine adapters."""

import math
import os
import shutil
import sys
from pathlib import Path

from ..color_bounds import compute_bounds
from ..solution_validator import validate_coloring
from .result_types import SolverResult


def prepare(graph, time_limit_s, num_workers, random_seed, upper_bound):
    if isinstance(time_limit_s, bool) or not math.isfinite(time_limit_s) or time_limit_s <= 0:
        raise ValueError("time_limit_s must be finite and positive")
    if type(num_workers) is not int or num_workers < 1:
        raise ValueError("num_workers must be a positive integer")
    if type(random_seed) is not int or not 0 <= random_seed < 2**31:
        raise ValueError("random_seed must fit a nonnegative signed 32-bit integer")
    bounds = compute_bounds(graph)
    if upper_bound is None:
        upper_bound = bounds.upper_bound
    if type(upper_bound) is not int or upper_bound < bounds.upper_bound:
        raise ValueError("upper_bound must include the validated greedy incumbent")
    return bounds, upper_bound


def trivial_result(graph, bounds, build_time_s):
    if not graph.edges:
        return SolverResult("OPTIMAL", bounds.coloring, bounds.upper_bound, bounds.upper_bound,
                            build_time_s=build_time_s, num_variables=0, num_constraints=0,
                            message="Empty or edgeless graph; optimum follows directly.")
    return None


def certified_bound(value, lower_bound, incumbent):
    """An integer objective lets us round a finite engine lower bound upward."""
    if value is None or not math.isfinite(value) or abs(value) >= 1e20:
        return lower_bound
    bound = max(lower_bound, math.ceil(value - 1e-6))
    if bound > incumbent:
        raise ValueError("Engine lower bound exceeds the validated incumbent")
    return bound


def integral_value(value):
    rounded = round(value)
    if not math.isfinite(value) or abs(value - rounded) > 1e-5:
        raise ValueError(f"Engine returned a nonintegral color: {value}")
    return int(rounded)


def engine_result(graph, bounds, coloring, raw_bound, *, optimal=False, **kwargs):
    objective = validate_coloring(graph, coloring)
    bound = certified_bound(raw_bound, bounds.lower_bound, objective)
    # Never label a gap-tolerance stop OPTIMAL unless the integer bound proves it.
    status = "OPTIMAL" if optimal and bound == objective else "FEASIBLE"
    return SolverResult(status, coloring, objective, bound, **kwargs)


def engine_error(exc, build_time_s, solve_time_s, num_variables, num_constraints):
    message = f"{type(exc).__name__}: {exc}"
    lower = message.lower()
    if any(word in lower for word in ("license", "licence", "community edition", "1016", "size-limited")):
        kind = "LICENSE"
    elif isinstance(exc, (ImportError, FileNotFoundError)) or "executable" in lower:
        kind = "ENVIRONMENT"
    else:
        kind = "SOLVER"
    return SolverResult("ERROR", build_time_s=build_time_s, solve_time_s=solve_time_s,
                        num_variables=num_variables, num_constraints=num_constraints,
                        message=message, error_kind=kind)


def cp_optimizer_executable():
    configured = os.environ.get("CPO_EXECUTABLE")
    if configured:
        return configured
    executable = shutil.which("cpoptimizer")
    if executable:
        return executable
    bundled = Path(sys.executable).parent / ("cpoptimizer.exe" if os.name == "nt" else "cpoptimizer")
    if bundled.is_file():
        return str(bundled)
    candidates = sorted(Path("C:/Program Files/IBM/ILOG").glob(
        "CPLEX_Studio*/cpoptimizer/bin/x64_win64/cpoptimizer.exe"))
    return str(candidates[-1]) if candidates else None
