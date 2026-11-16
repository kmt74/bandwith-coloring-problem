"""Hybrid assignment/order encoding for Bandwidth Coloring.

x[v,i] <-> (y[v,i] and not y[v,i-1]), where y[v,i] means c(v) <= i.
Monotone thresholds imply exactly one assignment without pairwise AMO.
Each edge-color distance implication has at most three literals:
    not x[u,i] or y[v,i-w] or not y[v,i+w-1].
Boundary thresholds are constants: y[v,0]=False and y[v,K]=True.
"""

from dataclasses import dataclass

from .pairwise_assignment import PairwiseEncoding, normalize_edges


@dataclass
class HybridEncoding(PairwiseEncoding):
    num_order_clauses: int = 0
    num_channeling_clauses: int = 0

    @property
    def num_threshold_variables(self) -> int:
        return self.num_vertices * max(self.num_colors - 1, 0)

    @property
    def num_variables(self) -> int:
        return self.num_vertices * self.num_colors + self.num_threshold_variables

    def threshold_var(self, vertex: int, threshold: int) -> int:
        if not 0 <= vertex < self.num_vertices or not 1 <= threshold < self.num_colors:
            raise IndexError("Vertex or threshold is outside the encoding domain")
        return (self.num_vertices * self.num_colors
                + vertex * (self.num_colors - 1) + threshold)

    def limit_assumptions(self, limit: int) -> list[int]:
        if not 1 <= limit <= self.num_colors:
            raise ValueError("Color limit is outside the encoding domain")
        if limit == self.num_colors:
            return []
        return [self.threshold_var(v, limit) for v in range(self.num_vertices)]

    def stats(self) -> dict:
        return {**super().stats(), "encoding": "hybrid",
                "num_threshold_variables": self.num_threshold_variables,
                "num_order_clauses": self.num_order_clauses,
                "num_channeling_clauses": self.num_channeling_clauses}


def encode_hybrid(graph, num_colors: int) -> HybridEncoding:
    n, k = int(graph.num_vertices), int(num_colors)
    if n < 0 or (n > 0 and k < 1):
        raise ValueError("Nonnegative vertices and a positive color domain are required")
    edges = normalize_edges(n, graph.edges)
    enc = HybridEncoding(n, max(k, 0))

    def le(v, i):
        if i <= 0:
            return False
        if i >= k:
            return True
        return enc.threshold_var(v, i)

    def negate(literal):
        return not literal if isinstance(literal, bool) else -literal

    def add_clause(*literals):
        if any(lit is True for lit in literals):
            return
        enc.clauses.append([lit for lit in literals if lit is not False])

    for v in range(n):
        for i in range(1, k - 1):
            add_clause(-enc.threshold_var(v, i), enc.threshold_var(v, i + 1))
    enc.num_order_clauses = len(enc.clauses)
    for v in range(n):
        for i in range(1, k + 1):
            x, current, previous = enc.var(v, i), le(v, i), le(v, i - 1)
            add_clause(-x, current)
            add_clause(-x, negate(previous))
            add_clause(x, negate(current), previous)
    enc.num_channeling_clauses = len(enc.clauses) - enc.num_order_clauses
    for u, v, w in edges:
        for i in range(1, k + 1):
            add_clause(-enc.var(u, i), le(v, i - w), negate(le(v, i + w - 1)))
    enc.num_edge_clauses = (len(enc.clauses) - enc.num_order_clauses
                            - enc.num_channeling_clauses)
    return enc
