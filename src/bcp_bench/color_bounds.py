"""Deterministic feasible upper bounds and mathematically safe lower bounds."""

from dataclasses import dataclass

from .solution_validator import validate_coloring
from .weighted_graph import WeightedGraph


@dataclass(frozen=True)
class ColorBounds:
    lower_bound: int
    upper_bound: int
    coloring: dict[int, int]


def lower_bound(graph: WeightedGraph) -> int:
    """Each edge of weight w needs maximum color >= w+1, since min color >=1."""
    return max((w + 1 for _, _, w in graph.edges), default=int(graph.num_vertices > 0))


def greedy_coloring(graph: WeightedGraph) -> dict[int, int]:
    """First-fit by descending weighted degree, degree, then vertex ID.

    Skip merged forbidden intervals from colored neighbors, so large weights
    do not require scanning every integer in the color domain.
    """
    neighbors: list[list[tuple[int, int]]] = [[] for _ in range(graph.num_vertices)]
    for u, v, w in graph.edges:
        neighbors[u].append((v, w))
        neighbors[v].append((u, w))
    order = sorted(range(graph.num_vertices), key=lambda v: (
        -sum(w for _, w in neighbors[v]), -len(neighbors[v]), v))
    coloring: dict[int, int] = {}
    for v in order:
        forbidden = sorted((max(1, coloring[u] - w + 1), coloring[u] + w - 1)
                           for u, w in neighbors[v] if u in coloring)
        color = 1
        for start, end in forbidden:
            if start > color:
                break
            color = max(color, end + 1)
        coloring[v] = color
    validate_coloring(graph, coloring)
    return coloring


def compute_bounds(graph: WeightedGraph) -> ColorBounds:
    coloring = greedy_coloring(graph)
    return ColorBounds(lower_bound(graph), validate_coloring(graph, coloring), coloring)
