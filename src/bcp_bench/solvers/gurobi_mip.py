"""Gurobi MIP adapter for BCP."""

import time

from ._assignment_mip import AssignmentModel
from ._common import engine_error, engine_result, prepare, trivial_result
from .result_types import SolverResult


def solve_bcp_gurobi(graph, time_limit_s=60.0, num_workers=1, random_seed=42, upper_bound=None):
    start = time.perf_counter()
    bounds, domain = prepare(graph, time_limit_s, num_workers, random_seed, upper_bound)
    trivial = trivial_result(graph, bounds, time.perf_counter() - start)
    if trivial:
        return trivial
    spec = AssignmentModel(graph, domain, bounds.lower_bound)
    build_time = solve_time = 0.0
    solve_start = None
    try:
        import gurobipy as gp

        with gp.Env(empty=True) as env:
            env.setParam("OutputFlag", 0)
            env.start()
            with gp.Model(env=env) as model:
                xs = list(model.addVars(spec.objective_index, vtype=gp.GRB.BINARY).values())
                maximum = model.addVar(lb=bounds.lower_bound, ub=domain, vtype=gp.GRB.INTEGER, obj=1.)
                variables = xs + [maximum]
                for indices, values, sense, rhs in spec.rows():
                    expression = gp.LinExpr(values, [variables[index] for index in indices])
                    model.addConstr(expression == rhs if sense == "E" else expression <= rhs)
                model.setAttr("Start", variables, spec.start_values(bounds.coloring))
                model.Params.Threads = num_workers
                model.Params.Seed = random_seed
                model.Params.TimeLimit = time_limit_s
                model.Params.MIPGap = 0.0
                model.Params.MIPGapAbs = 0.0
                model.update()
                build_time = time.perf_counter() - start
                solve_start = time.perf_counter()
                model.optimize()
                solve_time = time.perf_counter() - solve_start
                stats = dict(build_time_s=build_time, solve_time_s=solve_time,
                             num_variables=spec.num_variables, num_constraints=spec.num_constraints,
                             message=f"Gurobi status {model.Status}", wall_time_s=time.perf_counter() - start)
                if model.SolCount:
                    coloring = spec.decode(model.getAttr("X", variables))
                    return engine_result(graph, bounds, coloring, model.ObjBound,
                                         optimal=model.Status == gp.GRB.OPTIMAL, **stats)
                if model.Status == gp.GRB.INFEASIBLE:
                    return SolverResult("INFEASIBLE", **stats)
                if model.Status in (gp.GRB.TIME_LIMIT, gp.GRB.WORK_LIMIT, gp.GRB.NODE_LIMIT):
                    return SolverResult("TIMEOUT", bounds.coloring, bounds.upper_bound,
                                        bounds.lower_bound, **stats)
                return SolverResult("ERROR", error_kind="SOLVER_STATUS", **stats)
    except Exception as exc:
        if solve_start is None:
            build_time = time.perf_counter() - start
        else:
            solve_time = time.perf_counter() - solve_start
        return engine_error(exc, build_time, solve_time, spec.num_variables, spec.num_constraints)
