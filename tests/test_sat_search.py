"""SAT optima against brute force, solver reuse, and real timer interruption."""

import itertools
import random
import time

import pytest

pytest.importorskip("pysat")

from bcp_bench.color_bounds import compute_bounds
from bcp_bench.solution_validator import validate_coloring
from bcp_bench.solvers import _sat_search
from bcp_bench.solvers.sat_incremental import solve_bcp_sat_incremental
from bcp_bench.solvers.sat_repeated import solve_bcp_sat_repeated
from bcp_bench.weighted_graph import WeightedGraph

SEARCHES = [solve_bcp_sat_repeated, solve_bcp_sat_incremental]
ENCODINGS = ["pairwise", "sequential", "order", "hybrid"]
STRATEGIES = ["descending", "binary"]
IMPROVEMENT = WeightedGraph("improvement", 5, [(0, 1, 2), (0, 2, 2), (1, 2, 3),
                                              (1, 4, 1), (2, 3, 3), (3, 4, 1)])


def brute_optimum(graph):
    bounds = compute_bounds(graph)
    return next(k for k in range(bounds.lower_bound, bounds.upper_bound + 1)
                if any(all(abs(colors[u] - colors[v]) >= w for u, v, w in graph.edges)
                       for colors in itertools.product(range(1, k + 1), repeat=graph.num_vertices)))


@pytest.mark.parametrize("solve", SEARCHES)
@pytest.mark.parametrize("encoding", ENCODINGS)
@pytest.mark.parametrize("strategy", STRATEGIES)
def test_search_matches_brute_force(solve, encoding, strategy):
    rng = random.Random(9)
    graphs = [WeightedGraph("empty", 0, []), WeightedGraph("isolated", 4, []), IMPROVEMENT]
    for n in range(2, 5):
        for i in range(10):
            graphs.append(WeightedGraph(f"random-{n}-{i}", n,
                [(u, v, rng.randint(1, 3)) for u in range(n) for v in range(u + 1, n) if rng.random() < .65]))
    for graph in graphs:
        result = solve(graph, encoding=encoding, search_strategy=strategy, time_limit_s=2)
        assert result.status == "OPTIMAL"
        assert result.objective == result.best_bound == brute_optimum(graph)
        assert validate_coloring(graph, result.coloring) == result.objective
        assert result.wall_time_s >= result.build_time_s + result.solve_time_s


@pytest.mark.parametrize("encoding", ENCODINGS)
@pytest.mark.parametrize("strategy", STRATEGIES)
@pytest.mark.parametrize("solve,expected_instances", [(solve_bcp_sat_repeated, 2), (solve_bcp_sat_incremental, 1)])
def test_repeated_rebuilds_and_incremental_reuses(monkeypatch, encoding, strategy, solve, expected_instances):
    import pysat.solvers

    actual = pysat.solvers.Solver
    instances = []

    def factory(*args, **kwargs):
        instance = actual(*args, **kwargs)
        instances.append(instance)
        return instance

    monkeypatch.setattr(pysat.solvers, "Solver", factory)
    result = solve(IMPROVEMENT, encoding=encoding, search_strategy=strategy, time_limit_s=2)
    assert result.objective == 5 and result.status == "OPTIMAL"
    assert len(instances) == expected_instances
    assert result.num_sat_calls == 2


@pytest.mark.parametrize("solve", SEARCHES)
@pytest.mark.parametrize("encoding", ENCODINGS)
@pytest.mark.parametrize("strategy", STRATEGIES)
def test_unknown_never_becomes_optimal(monkeypatch, solve, encoding, strategy):
    monkeypatch.setattr(_sat_search, "timed_solve", lambda *args: None)
    result = solve(IMPROVEMENT, encoding=encoding, search_strategy=strategy)
    assert result.status == "TIMEOUT"
    assert result.objective == 6 and result.best_bound == 4
    validate_coloring(IMPROVEMENT, result.coloring)


def test_real_timer_interrupts_and_clears_solver():
    from pysat.examples.genhard import PHP
    from pysat.solvers import Solver

    with Solver(name="m22", bootstrap_with=PHP(nof_holes=20).clauses) as solver:
        start = time.perf_counter()
        assert _sat_search.timed_solve(solver, [], .02) is None
        assert time.perf_counter() - start < 2
        solver.add_clause([])
        assert solver.solve_limited(expect_interrupt=True) is False


@pytest.mark.parametrize("kwargs", [{"encoding": "bad"}, {"time_limit_s": 0}, {"num_workers": 2},
                                    {"random_seed": -1}, {"upper_bound": 1}, {"search_strategy": "bad"}])
def test_invalid_sat_configuration(kwargs):
    with pytest.raises(ValueError):
        solve_bcp_sat_incremental(IMPROVEMENT, **kwargs)


@pytest.mark.parametrize("encoding", ENCODINGS)
def test_binary_incremental_relaxes_limit_after_unsat(monkeypatch, encoding):
    # K5: LB=2, greedy UB=5. Binary trials 3 and 4 are both UNSAT.
    graph = WeightedGraph("K5", 5, [(u, v, 1) for u in range(5) for v in range(u + 1, 5)])
    actual = _sat_search.timed_solve
    observed = []

    def observe(solver, assumptions, seconds):
        observed.append((solver, list(assumptions)))
        return actual(solver, assumptions, seconds)

    monkeypatch.setattr(_sat_search, "timed_solve", observe)
    result = solve_bcp_sat_incremental(graph, encoding=encoding, search_strategy="binary")
    assert result.status == "OPTIMAL" and result.objective == result.best_bound == 5
    assert result.num_sat_calls == 2 and observed[0][0] is observed[1][0]
    assert observed[0][1] != observed[1][1]


@pytest.mark.parametrize("solve", SEARCHES)
def test_binary_unknown_preserves_prior_unsat_bound(monkeypatch, solve):
    graph = WeightedGraph("triangle-w2", 3, [(0, 1, 2), (1, 2, 2), (0, 2, 2)])
    answers = iter([False, None])  # UNSAT at 3, unknown at 4; optimum is 5.
    monkeypatch.setattr(_sat_search, "timed_solve", lambda *args: next(answers))
    result = solve(graph, encoding="order", search_strategy="binary")
    assert result.status == "TIMEOUT" and result.best_bound == 4 and result.objective == 5
    assert result.num_sat_calls == 2
    validate_coloring(graph, result.coloring, result.objective)


def test_binary_search_budget_is_shared_between_calls(monkeypatch):
    from types import SimpleNamespace

    graph = WeightedGraph("triangle-w2", 3, [(0, 1, 2), (1, 2, 2), (0, 2, 2)])
    clock = [0.0]
    remaining_budgets = []
    monkeypatch.setattr(_sat_search, "time", SimpleNamespace(perf_counter=lambda: clock[0]))

    def unsat_then_expire(solver, assumptions, seconds):
        remaining_budgets.append(seconds)
        clock[0] += 0.3
        return False

    monkeypatch.setattr(_sat_search, "timed_solve", unsat_then_expire)
    result = solve_bcp_sat_incremental(graph, encoding="order", search_strategy="binary", time_limit_s=.25)
    assert remaining_budgets == [.25]
    assert result.status == "TIMEOUT" and result.best_bound == 4 and result.objective == 5
    assert result.num_sat_calls == 1

@pytest.mark.parametrize("solve", SEARCHES)
@pytest.mark.parametrize("encoding", ["pairwise", "order", "hybrid"])
@pytest.mark.parametrize("strategy", STRATEGIES)
def test_explicit_minisatgh_backend_matches_brute_force(solve, encoding, strategy):
    result = solve(IMPROVEMENT, encoding=encoding, search_strategy=strategy, backend="mgh", time_limit_s=2)
    assert result.status == "OPTIMAL" and result.objective == result.best_bound == brute_optimum(IMPROVEMENT)
    assert result.message.startswith("MiniSatGH;")
    validate_coloring(IMPROVEMENT, result.coloring, result.objective)
