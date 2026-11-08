"""CP/MIP engines checked independently against exhaustive weighted colorings."""

import itertools
import random
from pathlib import Path

import pytest

from bcp_bench.color_bounds import compute_bounds
from bcp_bench.solution_validator import validate_coloring
from bcp_bench.solvers._assignment_mip import AssignmentModel
from bcp_bench.solvers.cplex_cp import solve_bcp_cplex_cp
from bcp_bench.solvers.cplex_mip import solve_bcp_cplex_mip
from bcp_bench.solvers.gurobi_mip import solve_bcp_gurobi
from bcp_bench.solvers.ortools_cp_sat import solve_bcp_ortools
from bcp_bench.weighted_graph import WeightedGraph, load_graph

ROOT = Path(__file__).resolve().parents[1]
SOLVERS = [("docplex", solve_bcp_cplex_cp), ("cplex", solve_bcp_cplex_mip),
           ("gurobipy", solve_bcp_gurobi), ("ortools", solve_bcp_ortools)]


def require_engine(result):
    if result.status == "ERROR" and result.error_kind in ("LICENSE", "ENVIRONMENT"):
        pytest.skip(result.message)
    assert result.status != "ERROR", result.message


@pytest.mark.parametrize("package,solve", SOLVERS)
def test_exact_solvers_on_examples(package, solve):
    pytest.importorskip(package)
    for path in sorted((ROOT / "data/examples").glob("*.json")):
        graph = load_graph(path)
        result = solve(graph, time_limit_s=3)
        require_engine(result)
        assert result.status == "OPTIMAL", result.message
        assert result.objective == result.best_bound == graph.metadata["known_optimum"]
        validate_coloring(graph, result.coloring, result.objective)


@pytest.mark.parametrize("package,solve", SOLVERS)
def test_exact_solvers_on_random_weighted_graphs(package, solve):
    pytest.importorskip(package)
    rng = random.Random(52)
    for i in range(10):
        graph = WeightedGraph(f"random-{i}", 4, [(u, v, rng.randint(1, 3))
            for u in range(4) for v in range(u + 1, 4) if rng.random() < .7])
        bounds = compute_bounds(graph)
        optimum = next(k for k in range(bounds.lower_bound, bounds.upper_bound + 1)
                       if any(all(abs(colors[u] - colors[v]) >= w for u, v, w in graph.edges)
                              for colors in itertools.product(range(1, k + 1), repeat=4)))
        result = solve(graph, time_limit_s=3)
        require_engine(result)
        assert result.status == "OPTIMAL", result.message
        assert result.objective == result.best_bound == optimum
        validate_coloring(graph, result.coloring, result.objective)


def test_shared_assignment_rows_match_integer_feasibility():
    graph = WeightedGraph("weighted-triangle", 3, [(0, 1, 2), (0, 2, 1), (1, 2, 1)])
    spec = AssignmentModel(graph, 4, 3)
    rows = list(spec.rows())
    assert len(rows) == spec.num_constraints == 18
    assert spec.num_variables == 13
    for colors in itertools.product(range(1, 5), repeat=3):
        coloring = dict(enumerate(colors))
        values = spec.start_values(coloring)
        mip_feasible = all((sum(values[i] * a for i, a in zip(indices, coefs)) == rhs if sense == "E"
                           else sum(values[i] * a for i, a in zip(indices, coefs)) <= rhs)
                          for indices, coefs, sense, rhs in rows)
        expected = all(abs(colors[u] - colors[v]) >= w for u, v, w in graph.edges)
        assert mip_feasible == expected
        assert spec.decode(values) == coloring


def test_model_statistics_are_identical_for_both_mip_engines():
    pytest.importorskip("cplex")
    pytest.importorskip("gurobipy")
    graph = load_graph(ROOT / "data/examples/triangle.json")
    cplex = solve_bcp_cplex_mip(graph, time_limit_s=2)
    gurobi = solve_bcp_gurobi(graph, time_limit_s=2)
    require_engine(cplex)
    require_engine(gurobi)
    assert cplex.num_variables == gurobi.num_variables
    assert cplex.num_constraints == gurobi.num_constraints


def test_license_errors_are_classified():
    from bcp_bench.solvers._common import engine_error

    result = engine_error(RuntimeError("CPLEX Error 1016: Community Edition. Problem size limits exceeded"), 1, 2, 1100, 10)
    assert result.status == "ERROR" and result.error_kind == "LICENSE"
