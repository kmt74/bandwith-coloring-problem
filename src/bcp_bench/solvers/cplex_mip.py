"""IBM CPLEX MIP adapter for BCP."""

import time
from itertools import islice

from ._assignment_mip import AssignmentModel
from ._common import engine_error, engine_result, prepare, trivial_result
from .result_types import SolverResult


def solve_bcp_cplex_mip(graph, time_limit_s=60.0, num_workers=1, random_seed=42, upper_bound=None):
    start = time.perf_counter()
    bounds, domain = prepare(graph, time_limit_s, num_workers, random_seed, upper_bound)
    trivial = trivial_result(graph, bounds, time.perf_counter() - start)
    if trivial:
        return trivial
    spec = AssignmentModel(graph, domain, bounds.lower_bound)
    model = None
    build_time = solve_time = 0.0
    solve_start = None
    try:
        import cplex

        model = cplex.Cplex()
        for setter in (model.set_log_stream, model.set_error_stream,
                       model.set_warning_stream, model.set_results_stream):
            setter(None)
        count = spec.objective_index
        model.variables.add(obj=[0.] * count + [1.], lb=[0.] * count + [bounds.lower_bound],
                            ub=[1.] * count + [domain], types="B" * count + "I")
        rows = iter(spec.rows())
        while batch := list(islice(rows, 500)):
            model.linear_constraints.add(
                lin_expr=[cplex.SparsePair(ind=indices, val=values) for indices, values, _, _ in batch],
                senses="".join(sense for _, _, sense, _ in batch), rhs=[rhs for _, _, _, rhs in batch])
        model.MIP_starts.add(cplex.SparsePair(ind=list(range(spec.num_variables)),
                                             val=spec.start_values(bounds.coloring)),
                             model.MIP_starts.effort_level.check_feasibility)
        model.parameters.threads.set(num_workers)
        model.parameters.randomseed.set(random_seed)
        model.parameters.timelimit.set(time_limit_s)
        model.parameters.mip.tolerances.mipgap.set(0.0)
        model.parameters.mip.tolerances.absmipgap.set(0.0)
        build_time = time.perf_counter() - start
        solve_start = time.perf_counter()
        model.solve()
        solve_time = time.perf_counter() - solve_start
        code = model.solution.get_status()
        message = model.solution.get_status_string()
        stats = dict(build_time_s=build_time, solve_time_s=solve_time,
                     num_variables=spec.num_variables, num_constraints=spec.num_constraints,
                     message=message, wall_time_s=time.perf_counter() - start)
        if model.solution.is_primal_feasible():
            coloring = spec.decode(model.solution.get_values())
            bound = model.solution.MIP.get_best_objective()
            return engine_result(graph, bounds, coloring, bound,
                                 optimal=code in (101, 102), **stats)
        if code == 103:
            return SolverResult("INFEASIBLE", **stats)
        if code in (107, 108, 131, 132):
            return SolverResult("TIMEOUT", bounds.coloring, bounds.upper_bound, bounds.lower_bound, **stats)
        return SolverResult("ERROR", error_kind="SOLVER_STATUS", **stats)
    except Exception as exc:
        if solve_start is None:
            build_time = time.perf_counter() - start
        else:
            solve_time = time.perf_counter() - solve_start
        return engine_error(exc, build_time, solve_time, spec.num_variables, spec.num_constraints)
    finally:
        if model is not None:
            model.end()
