"""Engine-independent assignment MIP used identically by CPLEX and Gurobi.

x[v,i] is binary; sum_i x[v,i]=1; K >= sum_i i*x[v,i].
For every edge (u,v,w) and color i:
  x[u,i] + sum_{j: abs(i-j)<w} x[v,j] <= 1.
The interval inequality is equivalent to all forbidden-pair inequalities on
integer assignments, using the exactly-one constraint for v. It avoids one
separate model row per forbidden pair while keeping the same color domain.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class AssignmentModel:
    graph: object
    upper_bound: int
    lower_bound: int

    @property
    def objective_index(self):
        return self.graph.num_vertices * self.upper_bound

    @property
    def num_variables(self):
        return self.objective_index + 1

    @property
    def num_constraints(self):
        return 2 * self.graph.num_vertices + len(self.graph.edges) * self.upper_bound

    def index(self, vertex, color):
        return vertex * self.upper_bound + color - 1

    def rows(self):
        k = self.upper_bound
        for v in range(self.graph.num_vertices):
            indices = list(range(v * k, (v + 1) * k))
            yield indices, [1] * k, "E", 1
            yield indices + [self.objective_index], list(range(1, k + 1)) + [-1], "L", 0
        for u, v, w in self.graph.edges:
            for i in range(1, k + 1):
                lo, hi = max(1, i - w + 1), min(k, i + w - 1)
                indices = [self.index(u, i)] + list(range(self.index(v, lo), self.index(v, hi) + 1))
                yield indices, [1] * len(indices), "L", 1

    def start_values(self, coloring):
        values = [0.0] * self.num_variables
        for v, color in coloring.items():
            values[self.index(v, color)] = 1.0
        values[self.objective_index] = max(coloring.values(), default=0)
        return values

    def decode(self, values):
        coloring = {}
        for v in range(self.graph.num_vertices):
            chosen = [i for i in range(1, self.upper_bound + 1) if values[self.index(v, i)] > .5]
            if len(chosen) != 1:
                raise ValueError(f"MIP assignment for vertex {v} has {len(chosen)} selected colors")
            coloring[v] = chosen[0]
        return coloring
