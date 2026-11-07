"""Script tiện ích để chạy thử nghiệm và đối chiếu các solver CP/MIP trên từng đồ thị."""

import argparse
import json
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Dict, List, Tuple

# Thêm thư mục src vào đường dẫn import package
repo_root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(repo_root / "src"))


@dataclass
class SimpleGraph:
    num_vertices: int
    edges: List[Tuple[int, int, int]]


def load_instance(map_name: str) -> Tuple[str, SimpleGraph]:
    """Tự động tìm và đọc file JSON của đồ thị."""
    if not map_name.endswith(".json"):
        map_name += ".json"

    # Tìm trong data/benchmark hoặc data/examples
    search_paths = [
        repo_root / "data" / "benchmark" / map_name,
        repo_root / "data" / "examples" / map_name,
    ]

    for p in search_paths:
        if p.exists():
            with open(p, "r", encoding="utf-8") as f:
                data = json.load(f)
            graph = SimpleGraph(
                num_vertices=data["vertices"],
                edges=[tuple(e) for e in data["edges"]]
            )
            return data.get("id", p.stem), graph

    raise FileNotFoundError(f"Không tìm thấy đồ thị '{map_name}' trong data/benchmark hay data/examples!")


def get_available_solvers() -> Dict[str, Callable]:
    """Đăng ký các bộ giải. Solver nào chưa code sẽ báo chưa sẵn sàng."""
    solvers = {}

    # 1. OR-Tools CP-SAT
    try:
        from bcp_bench.solvers.ortools_cp_sat import solve_bcp_ortools
        solvers["ortools"] = solve_bcp_ortools
    except (ImportError, AttributeError):
        pass

    # 2. Gurobi MIP
    try:
        from bcp_bench.solvers.gurobi_mip import solve_bcp_gurobi
        solvers["gurobi"] = solve_bcp_gurobi
    except (ImportError, AttributeError):
        pass

    # 3. CPLEX MIP
    try:
        from bcp_bench.solvers.cplex_mip import solve_bcp_cplex_mip
        solvers["cplex_mip"] = solve_bcp_cplex_mip
    except (ImportError, AttributeError):
        pass

    # 4. IBM CP Optimizer
    try:
        from bcp_bench.solvers.cplex_cp import solve_bcp_cplex_cp
        solvers["cplex_cp"] = solve_bcp_cplex_cp
    except (ImportError, AttributeError):
        pass

    return solvers


def main():
    parser = argparse.ArgumentParser(description="BCP Solver Tester")
    parser.add_argument(
        "solver",
        nargs="?",
        default="ortools",
        choices=["ortools", "gurobi", "cplex_mip", "cplex_cp", "all"],
        help="Tên solver cần test (mặc định: ortools, hoặc 'all' để so sánh tất cả)",
    )
    parser.add_argument(
        "map",
        nargs="?",
        default="GEOM20",
        help="Tên đồ thị JSON (mặc định: GEOM20)",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=10.0,
        help="Giới hạn thời gian mỗi solver (giây, mặc định: 10s)",
    )

    args = parser.parse_args()

    # Tải đồ thị
    try:
        instance_id, graph = load_instance(args.map)
    except FileNotFoundError as e:
        print(f"Lỗi: {e}")
        return

    print("=" * 65)
    print(f"ĐỒ THỊ: {instance_id} | Đỉnh: {graph.num_vertices} | Cạnh: {len(graph.edges)}")
    print(f"Hạn thời gian: {args.timeout}s")
    print("=" * 65)

    registered_solvers = get_available_solvers()

    solvers_to_run = (
        ["ortools", "gurobi", "cplex_mip", "cplex_cp"]
        if args.solver == "all"
        else [args.solver]
    )

    for name in solvers_to_run:
        print(f"\n--- Đang chạy [{name.upper()}] ---")
        if name not in registered_solvers:
            print(f"  [!] Solver '{name}' chưa được triển khai hoặc có lỗi cú pháp.")
            continue

        solver_func = registered_solvers[name]
        try:
            res = solver_func(graph, time_limit_s=args.timeout)
            print(f"  Trạng thái   : {res.status}")
            print(f"  Màu lớn nhất : {res.objective}")
            print(f"  Cận dưới     : {res.best_bound}")
            print(f"  Thời gian    : {round(res.solve_time_s, 4)}s (dựng mô hình: {round(res.build_time_s, 4)}s)")
            print(f"  Kích thước   : {res.num_variables} biến, {res.num_constraints} ràng buộc")
        except Exception as e:
            print(f"  [LỖI THỰC THI]: {e}")

    print("\n" + "=" * 65)


if __name__ == "__main__":
    main()