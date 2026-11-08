"""Independent checks shared by every solver and the benchmark writer."""

from collections.abc import Mapping, Sequence

from .weighted_graph import WeightedGraph


def validate_coloring(
    graph: WeightedGraph, coloring: Mapping[int, int] | Sequence[int],
    objective: int | None = None,
) -> int:
    """Return max color (0 on an empty graph), or raise ValueError with a reason."""
    if isinstance(coloring, Mapping):
        if any(type(v) is not int for v in coloring) or set(coloring) != set(range(graph.num_vertices)):
            raise ValueError("Coloring must contain exactly the integer vertices 0..n-1")
        colors = [coloring[v] for v in range(graph.num_vertices)]
    elif isinstance(coloring, Sequence) and not isinstance(coloring, (str, bytes)):
        colors = list(coloring)
        if len(colors) != graph.num_vertices:
            raise ValueError("Coloring must contain one color per vertex")
    else:
        raise ValueError("Coloring must be a vertex mapping or color sequence")
    if any(type(color) is not int or color < 1 for color in colors):
        raise ValueError("Colors must be positive integers")
    for u, v, weight in graph.edges:
        if abs(colors[u] - colors[v]) < weight:
            raise ValueError(f"Edge ({u}, {v}, {weight}) violated by colors {colors[u]}, {colors[v]}")
    actual = max(colors, default=0)
    if objective is not None and (type(objective) is not int or objective != actual):
        raise ValueError(f"Reported objective {objective!r} differs from maximum color {actual}")
    return actual
