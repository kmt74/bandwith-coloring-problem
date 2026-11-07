"""OR-Tools CP-SAT adapter for BCP."""

import time
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple
from ortools.sat.python import cp_model


@dataclass
class SolverResult:
    status: str                         
    coloring: Optional[Dict[int, int]]
    objective: Optional[int]     
    best_bound: Optional[float]       
    build_time_s: float        
    solve_time_s: float
    num_variables: int    
    num_constraints: int
    message: str = ""


def solve_bcp_ortools(
    graph: Any,
    time_limit_s: float = 60.0,
    num_workers: int = 1,
    random_seed: int = 42,
    upper_bound: Optional[int] = None
) -> SolverResult:
    t_build_start = time.perf_counter()

    num_vertices = graph.num_vertices
    edges = graph.edges

    # Trường hợp biên: Đồ thị không có đỉnh
    if num_vertices == 0:
        return SolverResult(
            status="OPTIMAL",
            coloring={},
            objective=0,
            best_bound=0.0,
            build_time_s=0.0,
            solve_time_s=0.0,
            num_variables=0,
            num_constraints=0,
            message="Đồ thị rỗng."
        )

    # Trường hợp biên: Đồ thị không có cạnh nào
    if not edges:
        build_time = time.perf_counter() - t_build_start
        return SolverResult(
            status="OPTIMAL",
            coloring={v: 1 for v in range(num_vertices)},
            objective=1,
            best_bound=1.0,
            build_time_s=build_time,
            solve_time_s=0.0,
            num_variables=0,
            num_constraints=0,
            message="Đồ thị không có cạnh, mọi đỉnh tô màu 1."
        )

    # 1. Tính cận trên (Upper Bound) sơ bộ nếu chưa được truyền vào
    if upper_bound is None:
        upper_bound = 1 + sum(w for _, _, w in edges)

    model = cp_model.CpModel()

    # 2. Khởi tạo biến màu cho mỗi đỉnh c(v) thuộc [1, upper_bound]
    c = {v: model.NewIntVar(1, upper_bound, f"c_{v}") for v in range(num_vertices)}

    # 3. Biến mục tiêu K: màu lớn nhất
    K = model.NewIntVar(1, upper_bound, "max_color")
    for v in range(num_vertices):
        model.Add(K >= c[v])

    # 4. Ràng buộc khoảng cách cạnh: |c(u) - c(v)| >= weight
    for u, v, weight in edges:
        b = model.NewBoolVar(f"b_{u}_{v}")
        # b = 1 => c[u] - c[v] >= weight
        model.Add(c[u] - c[v] >= weight).OnlyEnforceIf(b)
        # b = 0 => c[v] - c[u] >= weight
        model.Add(c[v] - c[u] >= weight).OnlyEnforceIf(b.Not())

    # 5. Hàm mục tiêu
    model.Minimize(K)

    build_time = time.perf_counter() - t_build_start

    # 6. Cấu hình Solver
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = time_limit_s
    solver.parameters.num_search_workers = num_workers
    solver.parameters.random_seed = random_seed

    # 7. Tiến hành giải
    t_solve_start = time.perf_counter()
    status = solver.Solve(model)
    solve_time = time.perf_counter() - t_solve_start

    # Đếm số lượng biến và ràng buộc trong mô hình
    num_vars = len(model.Proto().variables)
    num_cons = len(model.Proto().constraints)

    # 8. Xử lý kết quả trả về
    if status == cp_model.OPTIMAL:
        coloring = {v: solver.Value(c[v]) for v in range(num_vertices)}
        obj = int(solver.ObjectiveValue())
        best_bound = float(solver.BestObjectiveBound())
        return SolverResult(
            status="OPTIMAL",
            coloring=coloring,
            objective=obj,
            best_bound=best_bound,
            build_time_s=build_time,
            solve_time_s=solve_time,
            num_variables=num_vars,
            num_constraints=num_cons,
            message="Tìm thấy nghiệm tối ưu toàn cục."
        )

    elif status == cp_model.FEASIBLE:
        coloring = {v: solver.Value(c[v]) for v in range(num_vertices)}
        obj = int(solver.ObjectiveValue())
        best_bound = float(solver.BestObjectiveBound())
        return SolverResult(
            status="FEASIBLE",
            coloring=coloring,
            objective=obj,
            best_bound=best_bound,
            build_time_s=build_time,
            solve_time_s=solve_time,
            num_variables=num_vars,
            num_constraints=num_cons,
            message="Tìm thấy nghiệm khả thi nhưng hết giờ trước khi chứng minh tối ưu."
        )

    elif status == cp_model.INFEASIBLE:
        return SolverResult(
            status="INFEASIBLE",
            coloring=None,
            objective=None,
            best_bound=None,
            build_time_s=build_time,
            solve_time_s=solve_time,
            num_variables=num_vars,
            num_constraints=num_cons,
            message="Bài toán vô nghiệm."
        )

    else:
        # Hết giờ nhưng chưa tìm được bất kỳ nghiệm nào
        best_bound = float(solver.BestObjectiveBound()) if solver.BestObjectiveBound() else None
        return SolverResult(
            status="TIMEOUT",
            coloring=None,
            objective=None,
            best_bound=best_bound,
            build_time_s=build_time,
            solve_time_s=solve_time,
            num_variables=num_vars,
            num_constraints=num_cons,
            message="Timeout mà chưa tìm thấy nghiệm nào."
        )