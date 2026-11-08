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
IMPROVEMENT = WeightedGraph("improvement", 5, [(0, 1, 2), (0, 2, 2), (1, 2, 3),
                                              (1, 4, 1), (2, 3, 3), (3, 4, 1)])


def brute_optimum(graph):
    bounds = compute_bounds(graph)
    return next(k for k in range(bounds.lower_bound, bounds.upper_bound + 1)
                if any(all(abs(colors[u] - colors[v]) >= w for u, v, w in graph.edges)
                       for colors in itertools.product(range(1, k + 1), repeat=graph.num_vertices)))


@pytest.mark.parametrize("solve", SEARCHES)
@pytest.mark.parametrize("encoding", ["pairwise", "order"])
def test_search_matches_brute_force(solve, encoding):
    rng = random.Random(9)
    graphs = [WeightedGraph("empty", 0, []), WeightedGraph("isolated", 4, []), IMPROVEMENT]
    for n in range(2, 5):
        for i in range(10):
            graphs.append(WeightedGraph(f"random-{n}-{i}", n,
                [(u, v, rng.randint(1, 3)) for u in range(n) for v in range(u + 1, n) if rng.random() < .65]))
    for graph in graphs:
        result = solve(graph, encoding=encoding, time_limit_s=2)
        assert result.status == "OPTIMAL"
        assert result.objective == result.best_bound == brute_optimum(graph)
        assert validate_coloring(graph, result.coloring) == result.objective
        assert result.wall_time_s >= result.build_time_s + result.solve_time_s


@pytest.mark.parametrize("encoding", ["pairwise", "order"])
@pytest.mark.parametrize("solve,expected_instances", [(solve_bcp_sat_repeated, 2), (solve_bcp_sat_incremental, 1)])
def test_repeated_rebuilds_and_incremental_reuses(monkeypatch, encoding, solve, expected_instances):
    import pysat.solvers

    actual = pysat.solvers.Solver
    instances = []

    def factory(*args, **kwargs):
        instance = actual(*args, **kwargs)
        instances.append(instance)
        return instance

    monkeypatch.setattr(pysat.solvers, "Solver", factory)
    result = solve(IMPROVEMENT, encoding=encoding, time_limit_s=2)
    assert result.objective == 5 and result.status == "OPTIMAL"
    assert len(instances) == expected_instances


@pytest.mark.parametrize("solve", SEARCHES)
@pytest.mark.parametrize("encoding", ["pairwise", "order"])
def test_unknown_never_becomes_optimal(monkeypatch, solve, encoding):
    monkeypatch.setattr(_sat_search, "timed_solve", lambda *args: None)
    result = solve(IMPROVEMENT, encoding=encoding)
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
                                    {"random_seed": -1}, {"upper_bound": 1}])
def test_invalid_sat_configuration(kwargs):
    with pytest.raises(ValueError):
        solve_bcp_sat_incremental(IMPROVEMENT, **kwargs)
