"""Shared result contract. A timeout is never an optimality certificate."""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass
from enum import StrEnum
from numbers import Real


class SolverStatus(StrEnum):
    OPTIMAL = "OPTIMAL"
    FEASIBLE = "FEASIBLE"
    INFEASIBLE = "INFEASIBLE"
    TIMEOUT = "TIMEOUT"
    ERROR = "ERROR"


@dataclass
class SolverResult:
    status: SolverStatus | str
    coloring: dict[int, int] | None = None
    objective: int | None = None
    best_bound: float | None = None
    build_time_s: float = 0.0
    solve_time_s: float = 0.0
    num_variables: int | None = None
    num_constraints: int | None = None
    message: str = ""
    wall_time_s: float | None = None
    num_clauses: int | None = None
    error_kind: str | None = None
    num_sat_calls: int | None = None

    def __post_init__(self) -> None:
        self.status = SolverStatus(self.status)
        if self.wall_time_s is None:
            self.wall_time_s = self.build_time_s + self.solve_time_s
        for name in ("build_time_s", "solve_time_s", "wall_time_s", "best_bound"):
            value = getattr(self, name)
            if value is not None and (isinstance(value, bool) or not isinstance(value, Real)
                                      or not math.isfinite(value) or value < 0):
                raise ValueError(f"{name} must be finite and nonnegative")
        if self.wall_time_s + 1e-6 < self.build_time_s + self.solve_time_s:
            raise ValueError("wall_time_s must cover build_time_s + solve_time_s")
        for name in ("num_variables", "num_constraints", "num_clauses", "objective", "num_sat_calls"):
            value = getattr(self, name)
            if value is not None and (type(value) is not int or value < 0):
                raise ValueError(f"{name} must be a nonnegative integer")
        if (self.coloring is None) != (self.objective is None):
            raise ValueError("Coloring and objective must be present together")
        if self.coloring is not None:
            if (not isinstance(self.coloring, dict)
                    or any(type(v) is not int or v < 0 or type(c) is not int or c < 1
                           for v, c in self.coloring.items())):
                raise ValueError("Coloring must map nonnegative integer vertices to positive integers")
            if max(self.coloring.values(), default=0) != self.objective:
                raise ValueError("Objective must equal the maximum used color")
        if self.status in (SolverStatus.OPTIMAL, SolverStatus.FEASIBLE) and self.coloring is None:
            raise ValueError(f"{self.status} requires a coloring")
        if self.status in (SolverStatus.INFEASIBLE, SolverStatus.ERROR) and self.coloring is not None:
            raise ValueError(f"{self.status} cannot contain a coloring")
        if self.objective is not None and self.best_bound is not None and self.best_bound > self.objective + 1e-6:
            raise ValueError("Lower bound exceeds objective")
        if self.status == SolverStatus.OPTIMAL and (
            self.best_bound is None or abs(self.best_bound - self.objective) > 1e-6
        ):
            raise ValueError("OPTIMAL requires a bound equal to the objective")
        if self.status == SolverStatus.ERROR and not self.message:
            raise ValueError("ERROR requires a diagnostic message")

    def to_dict(self) -> dict:
        data = asdict(self)
        data["status"] = self.status.value
        return data
