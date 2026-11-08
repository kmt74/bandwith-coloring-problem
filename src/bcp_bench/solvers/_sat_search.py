"""Descending SAT search with timed, interruptible MiniSat calls."""

import random
import time
from threading import Timer

from ..sat_encodings.order_threshold import encode_order_threshold
from ..sat_encodings.pairwise_assignment import encode_pairwise
from ..solution_validator import validate_coloring
from ._common import prepare, trivial_result
from .result_types import SolverResult

SAT_BACKEND = "m22"
ENCODERS = {"pairwise": encode_pairwise, "order": encode_order_threshold}


def timed_solve(solver, assumptions, seconds):
    """Cancel/join before clearing or deleting the solver, including on errors."""
    timer = Timer(seconds, solver.interrupt)
    timer.daemon = True
    timer.start()
    try:
        return solver.solve_limited(assumptions=assumptions, expect_interrupt=True)
    finally:
        timer.cancel()
        timer.join()
        solver.clear_interrupt()


def solve_sat(graph, *, incremental, encoding="pairwise", time_limit_s=60.0,
              num_workers=1, random_seed=42, upper_bound=None):
    start = time.perf_counter()
    from pysat.solvers import Solver

    bounds, domain = prepare(graph, time_limit_s, num_workers, random_seed, upper_bound)
    if encoding not in ENCODERS:
        raise ValueError("encoding must be 'pairwise' or 'order'")
    if num_workers != 1:
        raise ValueError("SAT configurations support exactly one worker")
    build_time = time.perf_counter() - start
    trivial = trivial_result(graph, bounds, build_time)
    if trivial:
        return trivial
    incumbent = bounds.coloring.copy()
    objective = bounds.upper_bound
    lower = bounds.lower_bound
    solve_time = 0.0
    max_variables = max_clauses = 0
    rng = random.Random(random_seed)
    solver = None
    enc = None
    attempts = 0

    def result(status, message):
        return SolverResult(status, incumbent, objective, lower,
                            build_time_s=build_time, solve_time_s=solve_time,
                            num_variables=max_variables, num_clauses=max_clauses,
                            num_constraints=max_clauses,
                            wall_time_s=time.perf_counter() - start,
                            message=f"MiniSat22; {attempts} decision calls. {message}")

    try:
        while objective > lower:
            limit = objective - 1
            remaining = time_limit_s - solve_time
            if remaining <= 0:
                return result("TIMEOUT", "Search budget exhausted; keeping validated incumbent.")
            t_build = time.perf_counter()
            if solver is None or not incremental:
                if solver is not None:
                    solver.delete()
                    solver = None
                enc = ENCODERS[encoding](graph, domain if incremental else limit)
                solver = Solver(name=SAT_BACKEND, bootstrap_with=enc.clauses)
                # Seed controls initial polarities; no random seed API is assumed.
                solver.set_phases([v if rng.getrandbits(1) else -v
                                   for v in range(1, enc.num_variables + 1)])
                max_variables = max(max_variables, enc.num_variables)
                max_clauses = max(max_clauses, enc.num_clauses)
            assumptions = enc.limit_assumptions(limit) if incremental else []
            build_time += time.perf_counter() - t_build
            t_solve = time.perf_counter()
            answer = timed_solve(solver, assumptions, remaining)
            solve_time += time.perf_counter() - t_solve
            attempts += 1
            if answer is None:
                return result("TIMEOUT", "Interrupted without a proof; keeping validated incumbent.")
            if answer is False:
                lower = limit + 1
                return result("OPTIMAL", f"UNSAT at color limit {limit} proves optimality.")
            candidate = enc.decode(solver.get_model() or [])
            candidate_objective = validate_coloring(graph, candidate)
            if candidate_objective > limit:
                raise ValueError("SAT model violates the requested color limit")
            incumbent, objective = candidate, candidate_objective
        return result("OPTIMAL", "Validated incumbent reaches the mathematical lower bound.")
    finally:
        if solver is not None:
            solver.delete()
