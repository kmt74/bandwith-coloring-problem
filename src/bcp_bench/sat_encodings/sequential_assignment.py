"""Assignment encoding with Sinz sequential at-most-one constraints.

The assignment variables, at-least-one and edge clauses are identical to the
pairwise baseline. Only AMO changes: K-1 private auxiliary variables and
3*K-4 clauses per vertex for K >= 2. Auxiliary IDs follow all n*K color IDs.
No SAT package is needed to construct the CNF.
"""

from dataclasses import dataclass

from .pairwise_assignment import PairwiseEncoding, _add_edge_conflicts, normalize_edges


@dataclass
class SequentialEncoding(PairwiseEncoding):
    @property
    def num_auxiliary_variables(self) -> int:
        return self.num_vertices * max(self.num_colors - 1, 0)

    @property
    def num_variables(self) -> int:
        return self.num_vertices * self.num_colors + self.num_auxiliary_variables

    def stats(self) -> dict:
        return {**super().stats(), "encoding": "sequential",
                "num_auxiliary_variables": self.num_auxiliary_variables}


def encode_sequential(graph, num_colors: int) -> SequentialEncoding:
    n, k = int(graph.num_vertices), int(num_colors)
    if n < 0 or (n > 0 and k < 1):
        raise ValueError("Nonnegative vertices and a positive color domain are required")
    edges = normalize_edges(n, graph.edges)
    enc = SequentialEncoding(n, max(k, 0))
    for v in range(n):
        colors = [enc.var(v, i) for i in range(1, k + 1)]
        enc.clauses.append(colors)
        if k < 2:
            continue
        # s_i means that one of x_1 ... x_i has already been selected.
        offset = n * k + v * (k - 1)
        enc.clauses.append([-colors[0], offset + 1])
        for i in range(2, k):
            previous, current = offset + i - 1, offset + i
            enc.clauses.extend([[-colors[i - 1], current],
                                [-previous, current], [-colors[i - 1], -previous]])
        enc.clauses.append([-colors[-1], -(offset + k - 1)])
    enc.num_alo_clauses = n
    enc.num_amo_clauses = n * (3 * k - 4) if k >= 2 else 0
    _add_edge_conflicts(enc, edges)
    return enc
