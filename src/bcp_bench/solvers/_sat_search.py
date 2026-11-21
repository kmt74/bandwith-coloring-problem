"""Descending or binary optimization with timed, interruptible SAT calls."""

import random
import time
from threading import Timer

from ..sat_encodings.order_threshold import encode_order_threshold
from ..sat_encodings.pairwise_assignment import encode_pairwise
from ..sat_encodings.sequential_assignment import encode_sequential
from ..sat_encodings.hybrid_assignment_order import encode_hybrid
from ..solution_validator import validate_coloring
from ._common import prepare, trivial_result
from .result_types import SolverResult

SAT_BACKEND = "m22"
SAT_TIMEOUT_POLICY = "thread-interrupt"
ENCODERS = {"pairwise": encode_pairwise, "sequential": encode_sequential,
            "order": encode_order_threshold, "hybrid": encode_hybrid}
SEARCH_STRATEGIES = ("descending", "binary")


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
              num_workers=1, random_seed=42, upper_bound=None, search_strategy="descending", backend=SAT_BACKEND):
    start = time.perf_counter()
    from pysat.solvers import Solver

    bounds, domain = prepare(graph, time_limit_s, num_workers, random_seed, upper_bound)
    if encoding not in ENCODERS:
        raise ValueError(f"encoding must be one of {tuple(ENCODERS)}")
    if search_strategy not in SEARCH_STRATEGIES:
        raise ValueError(f"search_strategy must be one of {SEARCH_STRATEGIES}")
    if backend not in ("m22", "mgh"):
        raise ValueError("backend must be m22 or mgh")
    if num_workers != 1:
        raise ValueError("SAT configurations support exactly one worker")
    build_time = time.perf_counter() - start
    trivial = trivial_result(graph, bounds, build_time)
    if trivial:
        trivial.num_sat_calls = 0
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
                            num_sat_calls=attempts,
                            wall_time_s=time.perf_counter() - start,
                            message=f"{'MiniSat22' if backend == 'm22' else 'MiniSatGH'}; {search_strategy}; {attempts} decision calls. {message}")

    try:
        while objective > lower:
            limit = (objective - 1 if search_strategy == "descending"
                     else (lower + objective - 1) // 2)
            remaining = time_limit_s - solve_time
            if remaining <= 0:
                return result("TIMEOUT", "Search budget exhausted; keeping validated incumbent.")
            t_build = time.perf_counter()
            if solver is None or not incremental:
                if solver is not None:
                    solver.delete()
                    solver = None
                enc = ENCODERS[encoding](graph, domain if incremental else limit)
                solver = Solver(name=backend, bootstrap_with=enc.clauses)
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
                # Only a completed UNSAT call can raise the certified lower bound.
                # Binary search may now increase the next trial limit. Assumptions
                # must remain temporary, so a previous UNSAT cannot poison it.
                lower = limit + 1
                continue
            candidate = enc.decode(solver.get_model() or [])
            candidate_objective = validate_coloring(graph, candidate)
            if not lower <= candidate_objective <= limit:
                raise ValueError("SAT model violates the requested limit or certified lower bound")
            incumbent, objective = candidate, candidate_objective
        return result("OPTIMAL", "Validated incumbent meets the certified lower bound.")
    finally:
        if solver is not None:
            solver.delete()
