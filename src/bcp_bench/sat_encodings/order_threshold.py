"""Partial-order/threshold CNF for a fixed BCP color limit.

Mã hoá thứ tự (order / threshold encoding) cho Bandwidth Coloring Problem:

* Biến ``y[v, i]`` nghĩa là ``c(v) <= i``, với ``1 <= i <= K - 1``. Hai đầu
  mút là hằng Boolean, không cần biến:
  ``y[v, i] = False`` khi ``i <= 0`` (màu luôn ``>= 1``) và
  ``y[v, i] = True`` khi ``i >= K`` (màu luôn ``<= K``).
  Biến được đánh số ổn định ``y[v, i] = v * (K - 1) + i``.
* Đơn điệu: ``y[v, i] -> y[v, i+1]``, tức ``¬y[v,i] ∨ y[v,i+1]``.
  Nhờ vậy mỗi đỉnh tự động có đúng một màu, không cần ALO/AMO.
* Ràng buộc khoảng cách của cạnh ``(u, v, w)``: ``|c(u) - c(v)| >= w``.
  Với mỗi màu ``i`` của ``u``: nếu ``c(u) = i`` thì
  ``c(v) <= i - w`` hoặc ``c(v) >= i + w``. Viết thành một clause:

      ¬y[u,i] ∨ y[u,i-1] ∨ y[v,i-w] ∨ ¬y[v,i+w-1]

  (``c(u) = i`` tương đương ``y[u,i] ∧ ¬y[u,i-1]``). Literal có chỉ số ngoài
  ``1 .. K-1`` được thay bằng hằng ở trên: literal ``False`` bị bỏ khỏi clause.
  Không literal nào có thể thành ``True`` vì ``i <= K`` và ``w >= 1``.

So với pairwise: số biến ``n(K-1)`` thay vì ``nK``; mỗi cạnh chỉ sinh ``K``
clause (tối đa 4 literal) thay vì ``~K(2w-1)`` clause 2 literal; không có
``O(nK^2)`` clause AMO.

Giới hạn mức màu ``k <= K`` cho SAT incremental chỉ cần ``n`` assumption
``y[v, k]`` (``c(v) <= k``), xem :meth:`OrderEncoding.limit_assumptions`.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, Iterable, List, Optional

from .pairwise_assignment import Clause, normalize_edges


@dataclass
class OrderEncoding:
    """CNF order/threshold cho đúng một mức màu ``num_colors``."""

    num_vertices: int
    num_colors: int
    clauses: List[Clause] = field(default_factory=list)
    num_order_clauses: int = 0
    num_edge_clauses: int = 0
    # Biến phụ chỉ xuất hiện khi CNF vô nghiệm hiển nhiên (một clause bị rút
    # gọn thành rỗng), để khỏi đưa clause rỗng vào solver.
    contradiction_var: Optional[int] = None

    @property
    def num_threshold_variables(self) -> int:
        return self.num_vertices * max(self.num_colors - 1, 0)

    @property
    def num_variables(self) -> int:
        return self.num_threshold_variables + (1 if self.contradiction_var else 0)

    @property
    def num_clauses(self) -> int:
        return len(self.clauses)

    def var(self, vertex: int, threshold: int) -> int:
        """Số hiệu biến DIMACS của ``y[vertex, threshold]`` (``c(vertex) <= threshold``)."""
        if not 0 <= vertex < self.num_vertices:
            raise IndexError(f"Đỉnh {vertex} ngoài miền [0, {self.num_vertices})")
        if not 1 <= threshold <= self.num_colors - 1:
            raise IndexError(f"Ngưỡng {threshold} ngoài miền [1, {self.num_colors - 1}]")
        return vertex * (self.num_colors - 1) + threshold

    def limit_assumptions(self, limit: int) -> List[int]:
        """Assumptions ép mọi đỉnh dùng màu ``<= limit`` (cho SAT incremental).

        Trả về ``y[v, limit]`` cho mọi đỉnh; rỗng khi ``limit == K``.
        """
        if not 1 <= limit <= self.num_colors:
            raise ValueError(f"Mức màu {limit} ngoài miền [1, {self.num_colors}]")
        if limit == self.num_colors:
            return []
        return [self.var(v, limit) for v in range(self.num_vertices)]

    def decode(self, model: Iterable[int]) -> Dict[int, int]:
        """Giải mã model SAT thành ``{đỉnh: màu}``.

        Màu của ``v`` là ngưỡng nhỏ nhất ``i`` có ``y[v, i]`` đúng (``K`` nếu
        không có). Báo lỗi nếu model vi phạm tính đơn điệu.
        """
        true_vars = {lit for lit in model if lit > 0}
        k = self.num_colors
        coloring: Dict[int, int] = {}
        for v in range(self.num_vertices):
            values = [self.var(v, i) in true_vars for i in range(1, k)] + [True]
            color = values.index(True) + 1
            if not all(values[color - 1 :]):
                raise ValueError(f"Biến ngưỡng của đỉnh {v} không đơn điệu: {values}")
            coloring[v] = color
        return coloring

    def stats(self) -> Dict[str, Any]:
        """Kích thước mô hình để ghi vào kết quả benchmark."""
        return {
            "encoding": "order",
            "num_colors": self.num_colors,
            "num_variables": self.num_variables,
            "num_clauses": self.num_clauses,
            "num_order_clauses": self.num_order_clauses,
            "num_edge_clauses": self.num_edge_clauses,
        }


def encode_order_threshold(graph: Any, num_colors: int) -> OrderEncoding:
    """Dựng CNF order: SAT khi và chỉ khi tô được ``graph`` bằng màu ``1..num_colors``.

    ``graph`` cần có ``num_vertices`` và ``edges`` (danh sách ``(u, v, w)``,
    đỉnh đánh số từ 0), cùng giao diện với ``encode_pairwise``.
    """
    n = int(graph.num_vertices)
    k = int(num_colors)
    if n < 0:
        raise ValueError("Số đỉnh phải không âm")
    if n > 0 and k < 1:
        raise ValueError("Cần ít nhất 1 màu khi đồ thị có đỉnh")
    edges = normalize_edges(n, graph.edges)

    enc = OrderEncoding(num_vertices=n, num_colors=max(k, 0))
    clauses = enc.clauses
    stride = k - 1

    def le(v: int, i: int) -> Optional[int]:
        """Literal của ``c(v) <= i``; ``None`` nghĩa là hằng (xử lý ở nơi gọi)."""
        if i <= 0 or i >= k:
            return None
        return v * stride + i

    # Đơn điệu: c(v) <= i  ->  c(v) <= i+1.
    for v in range(n):
        for i in range(1, k - 1):
            clauses.append([-(v * stride + i), v * stride + i + 1])
    enc.num_order_clauses = n * max(k - 2, 0)

    # Cạnh (u, v, w): c(u) = i  ->  c(v) <= i-w  ∨  c(v) >= i+w.
    has_empty_clause = False
    for u, v, w in edges:
        for i in range(1, k + 1):
            clause: Clause = []
            lit = le(u, i)  # ¬(c(u) <= i); i >= K là True nên ¬ là False -> bỏ
            if lit is not None:
                clause.append(-lit)
            lit = le(u, i - 1)  # c(u) <= i-1; i-1 <= 0 là False -> bỏ
            if lit is not None:
                clause.append(lit)
            lit = le(v, i - w)  # c(v) <= i-w; i-w <= 0 là False -> bỏ
            if lit is not None:
                clause.append(lit)
            lit = le(v, i + w - 1)  # ¬(c(v) <= i+w-1); i+w-1 >= K là True -> bỏ
            if lit is not None:
                clause.append(-lit)
            if not clause:
                has_empty_clause = True
                continue
            clauses.append(clause)
    enc.num_edge_clauses = len(clauses) - enc.num_order_clauses

    if has_empty_clause:
        # Clause rỗng = vô nghiệm; mã hoá bằng z ∧ ¬z để mọi solver đều chấp nhận.
        z = enc.num_threshold_variables + 1
        enc.contradiction_var = z
        clauses.append([z])
        clauses.append([-z])

    return enc
