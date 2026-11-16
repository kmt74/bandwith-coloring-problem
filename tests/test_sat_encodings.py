"""Correctness tests for the BCP SAT encodings.

Ý tưởng chính: với đồ thị nhỏ, vét cạn mọi cách tô màu ``1..k`` để biết chắc
có tô được hay không, rồi so với kết quả SAT/UNSAT của CNF ở từng mức ``k``.
Mỗi nghiệm SAT còn được giải mã và kiểm tra lại từng cạnh.

All four encoders must implement clauses, decode and limit_assumptions.
"""

from __future__ import annotations

import itertools
import random
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Tuple

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

pysat_solvers = pytest.importorskip("pysat.solvers")

from bcp_bench.sat_encodings.pairwise_assignment import encode_pairwise, normalize_edges
from bcp_bench.sat_encodings.order_threshold import encode_order_threshold
from bcp_bench.sat_encodings.sequential_assignment import encode_sequential
from bcp_bench.sat_encodings.hybrid_assignment_order import encode_hybrid

SAT_SOLVER = "cadical195"


@dataclass
class Graph:
    num_vertices: int
    edges: List[Tuple[int, int, int]] = field(default_factory=list)


ENCODERS = {"pairwise": encode_pairwise, "sequential": encode_sequential,
            "order": encode_order_threshold, "hybrid": encode_hybrid}


# ---------------------------------------------------------------- helpers


def is_valid(graph: Graph, coloring: Dict[int, int], limit: int) -> bool:
    if sorted(coloring) != list(range(graph.num_vertices)):
        return False
    if any(not 1 <= c <= limit for c in coloring.values()):
        return False
    return all(abs(coloring[u] - coloring[v]) >= w for u, v, w in graph.edges)


def brute_force_feasible(graph: Graph, limit: int) -> bool:
    """Vét cạn: có cách tô bằng màu ``1..limit`` thoả mọi cạnh hay không."""
    n = graph.num_vertices
    for colors in itertools.product(range(1, limit + 1), repeat=n):
        if all(abs(colors[u] - colors[v]) >= w for u, v, w in graph.edges):
            return True
    return False


def brute_force_optimum(graph: Graph) -> int:
    limit = 1
    while not brute_force_feasible(graph, limit):
        limit += 1
    return limit


def solve(clauses, assumptions=()):
    with pysat_solvers.Solver(name=SAT_SOLVER, bootstrap_with=clauses) as solver:
        ok = solver.solve(assumptions=list(assumptions))
        return ok, solver.get_model() if ok else None


def random_graphs(count: int, seed: int, max_vertices: int = 5, max_weight: int = 4):
    rng = random.Random(seed)
    for _ in range(count):
        n = rng.randint(1, max_vertices)
        density = rng.choice([0.3, 0.6, 1.0])
        edges = [
            (u, v, rng.randint(1, max_weight))
            for u, v in itertools.combinations(range(n), 2)
            if rng.random() < density
        ]
        yield Graph(n, edges)


# Đồ thị viết tay với optimum biết trước.
KNOWN_OPTIMA = [
    pytest.param(Graph(1), 1, id="single-vertex"),
    pytest.param(Graph(4), 1, id="no-edges"),
    pytest.param(Graph(2, [(0, 1, 1)]), 2, id="edge-w1"),
    pytest.param(Graph(2, [(0, 1, 3)]), 4, id="edge-w3"),
    pytest.param(Graph(3, [(0, 1, 1), (1, 2, 1), (0, 2, 1)]), 3, id="triangle-w1"),
    pytest.param(Graph(3, [(0, 1, 2), (1, 2, 2), (0, 2, 2)]), 5, id="triangle-w2"),
    # Đường đi 0-1-2 trọng số 2: tô 1,3,1 nên chỉ cần 3 màu.
    pytest.param(Graph(3, [(0, 1, 2), (1, 2, 2)]), 3, id="path-w2"),
    # Sao: tâm phải lệch >= 3 so với mọi lá, tô tâm 1, lá 4.
    pytest.param(Graph(4, [(0, 1, 3), (0, 2, 3), (0, 3, 3)]), 4, id="star-w3"),
]


# ------------------------------------------------- correctness vs brute force


@pytest.mark.parametrize("encoder_name", sorted(ENCODERS))
@pytest.mark.parametrize("graph, optimum", KNOWN_OPTIMA)
def test_known_optima(encoder_name, graph, optimum):
    encode = ENCODERS[encoder_name]
    assert brute_force_optimum(graph) == optimum

    if optimum > 1:
        ok, _ = solve(encode(graph, optimum - 1).clauses)
        assert not ok, f"k={optimum - 1} phải UNSAT"

    enc = encode(graph, optimum)
    ok, model = solve(enc.clauses)
    assert ok, f"k={optimum} phải SAT"
    assert is_valid(graph, enc.decode(model), optimum)


@pytest.mark.parametrize("encoder_name", sorted(ENCODERS))
def test_every_limit_matches_brute_force(encoder_name):
    """Dựng CNF riêng cho từng k: SAT/UNSAT phải trùng vét cạn."""
    encode = ENCODERS[encoder_name]
    for graph in random_graphs(count=150, seed=2026):
        top = min(1 + sum(w for *_, w in graph.edges), 9)
        for limit in range(1, top + 1):
            expected = brute_force_feasible(graph, limit)
            enc = encode(graph, limit)
            ok, model = solve(enc.clauses)
            assert ok == expected, (graph, limit)
            if ok:
                assert is_valid(graph, enc.decode(model), limit), (graph, limit)


@pytest.mark.parametrize("encoder_name", sorted(ENCODERS))
def test_limit_assumptions_match_brute_force(encoder_name):
    """Một CNF miền đầy đủ + assumptions (kiểu incremental) phải trùng vét cạn."""
    encode = ENCODERS[encoder_name]
    for graph in random_graphs(count=150, seed=7):
        top = min(1 + sum(w for *_, w in graph.edges), 9)
        enc = encode(graph, top)
        with pysat_solvers.Solver(name=SAT_SOLVER, bootstrap_with=enc.clauses) as solver:
            # Relax after UNSAT too, as binary search does. Assumptions must
            # never become permanent constraints on subsequent SAT calls.
            for limit in [*range(top, 0, -1), *range(1, top + 1)]:
                expected = brute_force_feasible(graph, limit)
                ok = solver.solve(assumptions=enc.limit_assumptions(limit))
                assert ok == expected, (graph, limit)
                if ok:
                    assert is_valid(graph, enc.decode(solver.get_model()), limit)


# ------------------------------------------------- pairwise-specific checks


def test_pairwise_variable_mapping_is_stable():
    enc = encode_pairwise(Graph(3), 4)
    assert enc.num_variables == 12
    assert [enc.var(v, i) for v in range(3) for i in range(1, 5)] == list(range(1, 13))
    with pytest.raises(IndexError):
        enc.var(3, 1)
    with pytest.raises(IndexError):
        enc.var(0, 5)


def test_pairwise_clause_counts():
    graph = Graph(3, [(0, 1, 2), (1, 2, 1)])
    k = 4
    enc = encode_pairwise(graph, k)
    # Cạnh w=2: mỗi màu i cấm j với |i-j| <= 1 -> 2+3+3+2 = 10; cạnh w=1: 4.
    assert enc.num_alo_clauses == 3
    assert enc.num_amo_clauses == 3 * (k * (k - 1) // 2)
    assert enc.num_edge_clauses == 10 + 4
    assert enc.num_clauses == 3 + 18 + 14
    stats = enc.stats()
    assert stats["encoding"] == "pairwise"
    assert stats["num_clauses"] == enc.num_clauses
    assert stats["num_variables"] == 12


def test_pairwise_empty_graph():
    enc = encode_pairwise(Graph(0), 1)
    assert enc.clauses == []
    assert enc.decode([]) == {}


def test_pairwise_duplicate_edges_keep_max_weight():
    assert normalize_edges(3, [(1, 0, 2), (0, 1, 3), (2, 1, 1), (1, 2, 0)]) == [
        (0, 1, 3),
        (1, 2, 1),
    ]
    # Với trọng số gộp = 3 thì cần 4 màu, không phải 3.
    graph = Graph(2, [(0, 1, 2), (1, 0, 3)])
    ok, _ = solve(encode_pairwise(graph, 3).clauses)
    assert not ok
    ok, _ = solve(encode_pairwise(graph, 4).clauses)
    assert ok


@pytest.mark.parametrize(
    "graph, limit",
    [
        pytest.param(Graph(2, [(0, 0, 1)]), 3, id="self-loop"),
        pytest.param(Graph(2, [(0, 2, 1)]), 3, id="vertex-out-of-range"),
        pytest.param(Graph(2, [(0, -1, 1)]), 3, id="negative-vertex"),
        pytest.param(Graph(2, [(0, 1)]), 3, id="missing-weight"),
        pytest.param(Graph(2, [(0, 1, 1)]), 0, id="zero-colors"),
    ],
)
def test_pairwise_rejects_bad_input(graph, limit):
    with pytest.raises(ValueError):
        encode_pairwise(graph, limit)


def test_pairwise_limit_assumptions_bounds():
    enc = encode_pairwise(Graph(2, [(0, 1, 1)]), 3)
    assert enc.limit_assumptions(3) == []
    assert sorted(enc.limit_assumptions(2)) == sorted([-enc.var(0, 3), -enc.var(1, 3)])
    with pytest.raises(ValueError):
        enc.limit_assumptions(0)
    with pytest.raises(ValueError):
        enc.limit_assumptions(4)


def test_pairwise_decode_rejects_inconsistent_model():
    enc = encode_pairwise(Graph(2), 2)
    # Đỉnh 0 có hai màu, đỉnh 1 không có màu nào.
    bad_model = [enc.var(0, 1), enc.var(0, 2), -enc.var(1, 1), -enc.var(1, 2)]
    with pytest.raises(ValueError):
        enc.decode(bad_model)


# ---------------------------------------------------- order-specific checks


def test_order_variable_mapping_skips_boundary_thresholds():
    from bcp_bench.sat_encodings.order_threshold import encode_order_threshold

    enc = encode_order_threshold(Graph(3), 4)
    # Chỉ ngưỡng 1..K-1 là biến; y[v,K] luôn đúng nên không có biến.
    assert enc.num_variables == 9
    assert [enc.var(v, i) for v in range(3) for i in range(1, 4)] == list(range(1, 10))
    with pytest.raises(IndexError):
        enc.var(0, 4)
    with pytest.raises(IndexError):
        enc.var(0, 0)


def test_order_clause_counts():
    from bcp_bench.sat_encodings.order_threshold import encode_order_threshold

    graph = Graph(3, [(0, 1, 2), (1, 2, 1)])
    k = 4
    enc = encode_order_threshold(graph, k)
    assert enc.num_order_clauses == 3 * (k - 2)
    # Mỗi cạnh sinh đúng một clause cho mỗi màu i của đỉnh đầu.
    assert enc.num_edge_clauses == 2 * k
    assert enc.num_clauses == 6 + 8
    assert all(1 <= len(c) <= 4 for c in enc.clauses)
    assert enc.stats()["encoding"] == "order"


def test_order_single_color_with_edge_is_unsat_without_empty_clause():
    from bcp_bench.sat_encodings.order_threshold import encode_order_threshold

    enc = encode_order_threshold(Graph(2, [(0, 1, 1)]), 1)
    assert all(enc.clauses), "không được đưa clause rỗng vào solver"
    assert enc.contradiction_var == 1
    ok, _ = solve(enc.clauses)
    assert not ok


def test_order_single_color_without_edges():
    from bcp_bench.sat_encodings.order_threshold import encode_order_threshold

    enc = encode_order_threshold(Graph(3), 1)
    assert enc.num_variables == 0 and enc.clauses == []
    assert enc.decode([]) == {0: 1, 1: 1, 2: 1}


def test_order_limit_assumptions():
    from bcp_bench.sat_encodings.order_threshold import encode_order_threshold

    enc = encode_order_threshold(Graph(2, [(0, 1, 1)]), 4)
    assert enc.limit_assumptions(4) == []
    assert enc.limit_assumptions(2) == [enc.var(0, 2), enc.var(1, 2)]
    with pytest.raises(ValueError):
        enc.limit_assumptions(5)


def test_order_decode_rejects_non_monotone_model():
    from bcp_bench.sat_encodings.order_threshold import encode_order_threshold

    enc = encode_order_threshold(Graph(1), 4)
    # c <= 1 đúng nhưng c <= 2 sai: mâu thuẫn.
    with pytest.raises(ValueError):
        enc.decode([enc.var(0, 1), -enc.var(0, 2), enc.var(0, 3)])
    assert enc.decode([-enc.var(0, 1), enc.var(0, 2), enc.var(0, 3)]) == {0: 2}
    assert enc.decode([-enc.var(0, 1), -enc.var(0, 2), -enc.var(0, 3)]) == {0: 4}


def test_order_rejects_bad_input():
    from bcp_bench.sat_encodings.order_threshold import encode_order_threshold

    with pytest.raises(ValueError):
        encode_order_threshold(Graph(2, [(1, 1, 1)]), 3)
    with pytest.raises(ValueError):
        encode_order_threshold(Graph(2, [(0, 1, 1)]), 0)


@pytest.mark.parametrize("name", sorted(ENCODERS))
def test_every_coloring_has_exactly_the_expected_projection(name):
    """Test all assignments, not just existence of one feasible coloring."""
    graph = Graph(3, [(0, 1, 2), (1, 2, 3), (0, 2, 1)])
    for k in range(1, 6):
        enc = ENCODERS[name](graph, k)
        with pysat_solvers.Solver(name=SAT_SOLVER, bootstrap_with=enc.clauses) as solver:
            for colors in itertools.product(range(1, k + 1), repeat=3):
                fixed = []
                for v, color in enumerate(colors):
                    if name == "order":
                        if color < k:
                            fixed.append(enc.var(v, color))
                        if color > 1:
                            fixed.append(-enc.var(v, color - 1))
                    else:
                        fixed.append(enc.var(v, color))
                expected = all(abs(colors[u] - colors[v]) >= w for u, v, w in graph.edges)
                assert solver.solve(assumptions=fixed) == expected, (name, k, colors)
                if expected:
                    assert enc.decode(solver.get_model()) == dict(enumerate(colors))


def test_sequential_amo_is_linear_and_keeps_baseline_edge_clauses():
    graph = Graph(3, [(0, 1, 2), (1, 2, 1)])
    k = 20
    enc = encode_sequential(graph, k)
    baseline = encode_pairwise(graph, k)
    assert enc.num_auxiliary_variables == 3 * (k - 1)
    assert enc.num_variables == 3 * k + 3 * (k - 1)
    assert enc.num_amo_clauses == 3 * (3 * k - 4) < baseline.num_amo_clauses
    assert enc.clauses[-enc.num_edge_clauses:] == baseline.clauses[-baseline.num_edge_clauses:]
    assert enc.stats()["encoding"] == "sequential"


@pytest.mark.parametrize("k", [1, 2, 5])
def test_hybrid_channels_thresholds_and_assignments(k):
    enc = encode_hybrid(Graph(2), k)
    assert enc.num_variables == 2 * k + 2 * (k - 1)
    assert enc.num_edge_clauses == enc.num_amo_clauses == 0
    with pysat_solvers.Solver(name=SAT_SOLVER, bootstrap_with=enc.clauses) as solver:
        for color in range(1, k + 1):
            assert solver.solve(assumptions=[enc.var(0, color)])
            positive = set(lit for lit in solver.get_model() if lit > 0)
            for threshold in range(1, k):
                assert (enc.threshold_var(0, threshold) in positive) == (color <= threshold)
    assert enc.stats()["encoding"] == "hybrid"


@pytest.mark.parametrize("encode", [encode_sequential, encode_hybrid])
def test_new_encoders_boundaries_and_auxiliary_ids(encode):
    for k in [1, 2, 7]:
        enc = encode(Graph(3), k)
        ids = {abs(lit) for clause in enc.clauses for lit in clause}
        assert ids == set(range(1, enc.num_variables + 1))
        assert enc.limit_assumptions(k) == []
        with pytest.raises(ValueError):
            enc.limit_assumptions(0)
        with pytest.raises(ValueError):
            enc.limit_assumptions(k + 1)
    empty = encode(Graph(0), 0)
    assert empty.clauses == [] and empty.num_variables == 0 and empty.decode([]) == {}
    with pytest.raises(ValueError):
        encode(Graph(1), 0)
    with pytest.raises(ValueError):
        encode(Graph(2, [(0, 0, 1)]), 3)
