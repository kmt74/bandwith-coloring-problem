"""Rebuild and solve a BCP SAT model for each candidate color limit."""

from ._sat_search import solve_sat


def solve_bcp_sat_repeated(graph, time_limit_s=60.0, num_workers=1, random_seed=42,
                           upper_bound=None, encoding="pairwise", search_strategy="descending", backend="m22"):
    return solve_sat(graph, incremental=False, encoding=encoding, time_limit_s=time_limit_s,
                     num_workers=num_workers, random_seed=random_seed, upper_bound=upper_bound,
                     search_strategy=search_strategy, backend=backend)
