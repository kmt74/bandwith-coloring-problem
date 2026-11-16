"""Pairwise assignment CNF for a fixed BCP color limit.

Mã hoá trực tiếp (direct / assignment encoding) cho Bandwidth Coloring Problem:

* Biến ``x[v, i]`` (đỉnh ``v`` nhận màu ``i``, ``1 <= i <= K``) được đánh số
  ổn định ``x[v, i] = v * K + i``, nên biến nằm trong ``1 .. n*K``.
* At-least-one (ALO): mỗi đỉnh có ít nhất một màu.
* At-most-one (AMO) dạng pairwise: với mọi ``i < j``, ``¬x[v,i] ∨ ¬x[v,j]``.
* Với mỗi cạnh ``(u, v, w)``, cấm mọi cặp màu ``(i, j)`` có ``|i - j| < w``:
  ``¬x[u,i] ∨ ¬x[v,j]``.

Màu đánh số từ 1, giống solver OR-Tools CP-SAT, nên màu lớn nhất chính là số
màu ``K`` (giá trị mục tiêu).

Để dùng cho SAT incremental: dựng CNF một lần với miền đầy đủ ``K = UB``, rồi
giới hạn về ``k <= K`` bằng :meth:`PairwiseEncoding.limit_assumptions`, trả về
các literal ``¬x[v,i]`` với mọi ``i > k``. CNF gốc không đổi nên solver giữ
được learned clauses giữa các mức màu.

Module chỉ sinh CNF dưới dạng ``list[list[int]]`` (chuẩn DIMACS), không phụ
thuộc thư viện SAT nào; solver (PySAT, ...) do ``sat_repeated`` /
``sat_incremental`` chọn.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, Iterable, List, Sequence, Tuple

Clause = List[int]
Edge = Tuple[int, int, int]


def normalize_edges(num_vertices: int, edges: Iterable[Sequence[int]]) -> List[Edge]:
    """Chuẩn hoá cạnh về ``(u, v, w)`` với ``u < v``, gộp cạnh trùng.

    Cạnh trùng (cùng cặp đỉnh) giữ trọng số lớn nhất, vì ràng buộc mạnh hơn bao
    hàm ràng buộc yếu hơn. Cạnh có ``w <= 0`` không ràng buộc gì nên bị bỏ.
    Parser ``weighted_graph.py`` đã nên từ chối dữ liệu xấu; ở đây vẫn kiểm tra
    lại để encoding không âm thầm sinh CNF sai.
    """
    merged: Dict[Tuple[int, int], int] = {}
    for edge in edges:
        if len(edge) != 3:
            raise ValueError(f"Cạnh phải có dạng (u, v, w), nhận được {edge!r}")
        u, v, w = (int(x) for x in edge)
        if not (0 <= u < num_vertices and 0 <= v < num_vertices):
            raise ValueError(f"Cạnh {edge!r} có đỉnh ngoài miền [0, {num_vertices})")
        if u == v:
            raise ValueError(f"Cạnh tự khuyên {edge!r} không hợp lệ cho BCP")
        if w <= 0:
            continue
        key = (u, v) if u < v else (v, u)
        merged[key] = max(merged.get(key, 0), w)
    return [(u, v, w) for (u, v), w in sorted(merged.items())]


@dataclass
class PairwiseEncoding:
    """CNF pairwise cho đúng một mức màu ``num_colors``."""

    num_vertices: int
    num_colors: int
    clauses: List[Clause] = field(default_factory=list)
    num_alo_clauses: int = 0
    num_amo_clauses: int = 0
    num_edge_clauses: int = 0

    @property
    def num_variables(self) -> int:
        return self.num_vertices * self.num_colors

    @property
    def num_clauses(self) -> int:
        return len(self.clauses)

    def var(self, vertex: int, color: int) -> int:
        """Số hiệu biến DIMACS của ``x[vertex, color]`` (màu từ 1)."""
        if not 0 <= vertex < self.num_vertices:
            raise IndexError(f"Đỉnh {vertex} ngoài miền [0, {self.num_vertices})")
        if not 1 <= color <= self.num_colors:
            raise IndexError(f"Màu {color} ngoài miền [1, {self.num_colors}]")
        return vertex * self.num_colors + color

    def limit_assumptions(self, limit: int) -> List[int]:
        """Assumptions ép mọi đỉnh dùng màu ``<= limit`` (cho SAT incremental).

        Trả về ``¬x[v,i]`` với mọi đỉnh ``v`` và mọi ``limit < i <= K``.
        """
        if not 1 <= limit <= self.num_colors:
            raise ValueError(f"Mức màu {limit} ngoài miền [1, {self.num_colors}]")
        return [
            -self.var(v, i)
            for v in range(self.num_vertices)
            for i in range(limit + 1, self.num_colors + 1)
        ]

    def decode(self, model: Iterable[int]) -> Dict[int, int]:
        """Giải mã model SAT thành ``{đỉnh: màu}``.

        ``model`` là danh sách literal như PySAT ``get_model()`` trả về. Báo lỗi
        nếu một đỉnh không có đúng một màu (dấu hiệu CNF hoặc solver sai).
        """
        true_vars = {lit for lit in model if lit > 0}
        coloring: Dict[int, int] = {}
        for v in range(self.num_vertices):
            colors = [i for i in range(1, self.num_colors + 1) if self.var(v, i) in true_vars]
            if len(colors) != 1:
                raise ValueError(f"Đỉnh {v} có {len(colors)} màu trong model: {colors}")
            coloring[v] = colors[0]
        return coloring

    def stats(self) -> Dict[str, Any]:
        """Kích thước mô hình để ghi vào kết quả benchmark."""
        return {
            "encoding": "pairwise",
            "num_colors": self.num_colors,
            "num_variables": self.num_variables,
            "num_clauses": self.num_clauses,
            "num_alo_clauses": self.num_alo_clauses,
            "num_amo_clauses": self.num_amo_clauses,
            "num_edge_clauses": self.num_edge_clauses,
        }


def encode_pairwise(graph: Any, num_colors: int) -> PairwiseEncoding:
    """Dựng CNF pairwise: SAT khi và chỉ khi tô được ``graph`` bằng màu ``1..num_colors``.

    ``graph`` cần có ``num_vertices`` và ``edges`` (danh sách ``(u, v, w)``,
    đỉnh đánh số từ 0), giống đối tượng mà solver CP-SAT đang dùng.
    """
    n = int(graph.num_vertices)
    k = int(num_colors)
    if n < 0:
        raise ValueError("Số đỉnh phải không âm")
    if n > 0 and k < 1:
        raise ValueError("Cần ít nhất 1 màu khi đồ thị có đỉnh")
    edges = normalize_edges(n, graph.edges)

    enc = PairwiseEncoding(num_vertices=n, num_colors=max(k, 0))
    clauses = enc.clauses

    def x(v: int, i: int) -> int:
        return v * k + i

    # ALO + pairwise AMO: mỗi đỉnh đúng một màu.
    for v in range(n):
        clauses.append([x(v, i) for i in range(1, k + 1)])
        for i in range(1, k + 1):
            neg_i = -x(v, i)
            for j in range(i + 1, k + 1):
                clauses.append([neg_i, -x(v, j)])
    enc.num_alo_clauses = n
    enc.num_amo_clauses = n * k * (k - 1) // 2

    _add_edge_conflicts(enc, edges)
    return enc


def _add_edge_conflicts(enc: PairwiseEncoding, edges: Iterable[Edge]) -> None:
    """Shared distance clauses for both assignment AMO variants."""
    k = enc.num_colors
    edge_count = 0
    for u, v, w in edges:
        for i in range(1, k + 1):
            neg_ui = -(u * k + i)
            lo = max(1, i - w + 1)
            hi = min(k, i + w - 1)
            for j in range(lo, hi + 1):
                enc.clauses.append([neg_ui, -(v * k + j)])
            edge_count += hi - lo + 1
    enc.num_edge_clauses = edge_count
