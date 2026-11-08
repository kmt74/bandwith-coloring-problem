"""IBM CP Optimizer adapter for BCP."""

import time

from ._common import (cp_optimizer_executable, engine_error, engine_result,
                      integral_value, prepare, trivial_result)
from .result_types import SolverResult


def solve_bcp_cplex_cp(graph, time_limit_s=60.0, num_workers=1, random_seed=42, upper_bound=None):
    start = time.perf_counter()
    bounds, domain = prepare(graph, time_limit_s, num_workers, random_seed, upper_bound)
    trivial = trivial_result(graph, bounds, time.perf_counter() - start)
    if trivial:
        return trivial
    num_variables = graph.num_vertices + 1
    num_constraints = graph.num_vertices + len(graph.edges)
    build_time = solve_time = 0.0
    solve_start = None
    try:
        from docplex.cp.model import CpoModel
        from docplex.cp.solution import CpoModelSolution

        model = CpoModel()
        colors = [model.integer_var(min=1, max=domain, name=f"c_{v}") for v in range(graph.num_vertices)]
        maximum = model.integer_var(min=bounds.lower_bound, max=domain, name="max_color")
        for color in colors:
            model.add(maximum >= color)
        for u, v, weight in graph.edges:
            model.add(model.abs(colors[u] - colors[v]) >= weight)
        model.add(model.minimize(maximum))
        initial = CpoModelSolution()
        for v, color in enumerate(colors):
            initial.add_integer_var_solution(color, bounds.coloring[v])
        initial.add_integer_var_solution(maximum, bounds.upper_bound)
        model.set_starting_point(initial)
        kwargs = dict(TimeLimit=time_limit_s, Workers=num_workers, RandomSeed=random_seed,
                      LogVerbosity="Quiet",
                      OptimalityTolerance=0, RelativeOptimalityTolerance=0)
        executable = cp_optimizer_executable()
        if executable:
            kwargs["execfile"] = executable
        build_time = time.perf_counter() - start
        solve_start = time.perf_counter()
        raw = model.solve(**kwargs)
        solve_time = time.perf_counter() - solve_start
        status = raw.get_solve_status()
        stats = dict(build_time_s=build_time, solve_time_s=solve_time,
                     num_variables=num_variables, num_constraints=num_constraints,
                     message=f"CP Optimizer: {status}; {raw.get_search_status()}",
                     wall_time_s=time.perf_counter() - start)
        if raw.is_solution():
            coloring = {v: integral_value(raw[color]) for v, color in enumerate(colors)}
            return engine_result(graph, bounds, coloring, raw.get_objective_bound(),
                                 optimal=raw.is_solution_optimal(), **stats)
        if status == "Infeasible":
            return SolverResult("INFEASIBLE", **stats)
        if status == "Unknown" and raw.get_search_status() in ("SearchStopped", "SearchCompleted"):
            return SolverResult("TIMEOUT", bounds.coloring, bounds.upper_bound, bounds.lower_bound, **stats)
        return SolverResult("ERROR", error_kind="SOLVER_STATUS", **stats)
    except Exception as exc:
        if solve_start is None:
            build_time = time.perf_counter() - start
        else:
            solve_time = time.perf_counter() - solve_start
        return engine_error(exc, build_time, solve_time, num_variables, num_constraints)
