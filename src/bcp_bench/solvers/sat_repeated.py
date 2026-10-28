"""Rebuild and solve a BCP SAT model for each candidate color limit."""

# TODO: Choose pairwise or order encoding, then construct a new CNF/solver per limit.
# TODO: Search downward from a validated feasible upper bound until UNSAT or timeout.
# TODO: Decode and validate each SAT solution; report optimality only with proof.
# TODO: Record model build and solve time across all attempted limits.
