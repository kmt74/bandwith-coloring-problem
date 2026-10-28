"""Reuse one BCP SAT solver across candidate color limits."""

# TODO: Build one full-domain pairwise or order CNF and keep one solver instance.
# TODO: Enforce each changing color limit with assumptions, preserving learned clauses.
# TODO: Decode/validate solutions and distinguish proven optimum from timeout incumbent.
# TODO: Record initial build time and cumulative solve time consistently with repeated SAT.
