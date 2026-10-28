# Bandwidth Coloring Problem (BCP)

Khung mã nguồn cho Bài tập lớn số 2: so sánh các cách mô hình hóa và giải **Bandwidth Coloring Problem** bằng SAT, CP và MIP. Đây là **skeleton**: các tệp Python mới chỉ ghi việc cần làm (TODO), chưa có thuật toán chạy được hoặc kết quả thực nghiệm. Mục tiêu của khung là để nhóm phân công và triển khai mà không phải đổi cấu trúc giữa chừng.

## 1. Bài toán và phạm vi

Cho đồ thị vô hướng có trọng số dương `G = (V, E, w)`. Gán cho mỗi đỉnh `v` một màu nguyên dương `c(v)` sao cho với mọi cạnh `{u, v}`:

```text
|c(u) - c(v)| >= w(u, v)
```

Giá trị cần **tối thiểu hóa** là màu lớn nhất `max(c(v))`. Màu được đánh số từ `1`; trọng số cạnh là số nguyên dương. Một nghiệm hợp lệ chưa mặc nhiên là nghiệm tối ưu: cần chứng minh không có nghiệm với mức màu nhỏ hơn, hoặc nhận được chứng nhận tối ưu từ bộ giải.

Phạm vi được chốt theo đề BTL2 và paper BCP trong bộ tài liệu được cung cấp:

| Cấu hình dự kiến | Mô hình | Cách giải |
| --- | --- | --- |
| `sat-pairwise-repeated` | Assignment, pairwise CNF | Dựng và giải CNF riêng cho từng mức màu |
| `sat-pairwise-incremental` | Assignment, pairwise CNF | Một solver SAT, thay mức màu bằng assumptions |
| `sat-order-repeated` | Order/threshold CNF | Dựng và giải CNF riêng cho từng mức màu |
| `sat-order-incremental` | Order/threshold CNF | Một solver SAT, thay mức màu bằng assumptions |
| `cplex-cp` | Constraint Programming | IBM CP Optimizer |
| `cplex-mip` | Mixed Integer Programming | IBM CPLEX |
| `gurobi-mip` | Mixed Integer Programming | Gurobi |
| `cp-sat` | Constraint Programming/SAT | OR-Tools CP-SAT |

**Có 2 encoding SAT và 2 chiến lược SAT, tạo 4 cấu hình SAT; không phải 4 encoding.** Bốn bộ giải còn lại tạo tổng cộng 8 cấu hình so sánh. Hai cách SAT cần áp dụng cho *cùng một encoding* để phép so sánh có ý nghĩa. CPLEX CP, CPLEX MIP, Gurobi và CP-SAT cần dùng cùng định nghĩa bài toán, đầu vào và kiểm tra nghiệm.

## 2. Quy ước mô hình cần triển khai

### SAT pairwise assignment

- Biến `x[v, i]` biểu thị đỉnh `v` nhận màu `i`.
- Mỗi đỉnh nhận đúng một màu: ít nhất một màu và **at-most-one bằng pairwise clauses**.
- Với mỗi cạnh `{u, v}` có trọng số `d`, cấm mọi cặp `(i, j)` có `|i-j| < d` bằng clause `¬x[u,i] ∨ ¬x[v,j]`.
- Không thay pairwise AMO bằng sequential/commander/product trong 4 cấu hình bắt buộc. Paper BCP có mô hình assignment tham khảo; yêu cầu cụ thể của đề là pairwise.

### SAT order encoding

- Biến `y[v, i]` biểu thị `c(v) > i`. Thêm ràng buộc đơn điệu `y[v,i+1] => y[v,i]` và các giá trị biên để mỗi đỉnh có đúng một màu.
- Dùng ràng buộc khoảng cách theo mô hình partial-ordering BCP trong paper, với một nhóm clause cho mỗi cạnh và mức màu. Xử lý chỉ số ngoài miền bằng hằng Boolean, không tạo biến giả sai nghĩa.
- Giải mã nghiệm từ các biến ngưỡng rồi đưa qua cùng bộ kiểm tra độc lập như mọi solver khác.

### Tìm màu tối ưu bằng SAT

- `color_bounds.py` tạo một nghiệm tham lam hợp lệ làm cận trên ban đầu và cận dưới an toàn. Cận dưới yếu vẫn đúng; không được dùng cận chưa chứng minh.
- Thử giảm mức màu từ cận trên. Với `repeated`, dựng CNF và solver mới ở mỗi mức. Với `incremental`, dựng một CNF trên miền màu chung và dùng cùng solver với assumptions tương ứng mỗi mức; không dựng lại solver giữa các lần gọi.
- Khi mức kế tiếp trả về `UNSAT`, nghiệm hợp lệ tốt nhất trước đó được chứng minh tối ưu. Nếu hết giờ trước khi chứng minh, báo `FEASIBLE`/`TIMEOUT` cùng cận và nghiệm hiện có; không ghi `OPTIMAL`.
- Thời gian dựng mô hình, thời gian giải và tổng thời gian của hai chiến lược phải được tính theo cùng quy ước.

### CP/MIP

- CP Optimizer và CP-SAT: biến màu nguyên, ràng buộc khoảng cách tuyệt đối và tối thiểu hóa màu lớn nhất.
- CPLEX MIP và Gurobi MIP: cùng một mô hình toán học để so sánh hai engine công bằng; có thể dùng biến gán màu nhị phân cùng biến màu lớn nhất.
- Mọi adapter chuyển trạng thái riêng của solver về hợp đồng kết quả chung trong `result_types.py`. Cần phân biệt nghiệm khả thi, tối ưu, không khả thi đã chứng minh, hết giờ và lỗi môi trường/giấy phép.

## 3. Cấu trúc repo và đầu việc từng phần

```text
BCP/
├── README.md                         # Phạm vi, mô hình, cách làm và quy trình thực nghiệm
├── pyproject.toml                    # Metadata Python; bổ sung dependencies khi triển khai
├── .gitignore
├── .gitattributes                   # Quy ước LF cho mã nguồn và tài liệu
├── src/bcp_bench/
│   ├── __init__.py
│   ├── weighted_graph.py            # Đọc và kiểm tra instance đồ thị có trọng số
│   ├── solution_validator.py        # Kiểm tra nghiệm và objective độc lập
│   ├── color_bounds.py              # Nghiệm tham lam, cận trên và cận dưới an toàn
│   ├── sat_encodings/
│   │   ├── __init__.py
│   │   ├── pairwise_assignment.py    # CNF assignment + pairwise AMO + cấm cặp màu
│   │   └── order_threshold.py       # CNF order/threshold + ràng buộc khoảng cách
│   ├── solvers/
│   │   ├── __init__.py
│   │   ├── result_types.py           # Kiểu kết quả, trạng thái và số đo chung
│   │   ├── sat_repeated.py           # Giải lặp, dựng lại CNF cho từng mức màu
│   │   ├── sat_incremental.py        # Giải tăng dần, giữ solver và dùng assumptions
│   │   ├── cplex_cp.py               # IBM CP Optimizer
│   │   ├── cplex_mip.py              # IBM CPLEX MIP
│   │   ├── gurobi_mip.py             # Gurobi MIP
│   │   └── ortools_cp_sat.py         # OR-Tools CP-SAT
│   └── benchmark.py                 # Điều phối cùng instance, limit, lặp và ghi JSONL
├── scripts/
│   ├── run_benchmark.py             # CLI chạy 1 instance hoặc cả bộ dữ liệu
│   ├── check_environment.py         # Kiểm tra package, executable và license cần thiết
│   └── summarize_results.py         # Tổng hợp JSONL thành CSV/bảng cho báo cáo
├── data/
│   ├── examples/README.md           # Định dạng và ca thử nhỏ sẽ bổ sung
│   └── benchmark/README.md          # Nguồn, license, manifest và dữ liệu thật sẽ bổ sung
├── tests/
│   ├── test_graph_and_validator.py   # Đầu vào lỗi, nghiệm đúng/sai, objective
│   ├── test_sat_encodings.py         # So CNF với lời giải vét cạn trên đồ thị nhỏ
│   ├── test_sat_search.py            # Repeated/incremental cho cùng optimum
│   ├── test_exact_solvers.py         # Đối chiếu các solver có cài đặt
│   └── test_benchmark.py             # Trạng thái, số đo và JSONL
├── results/
│   ├── raw/.gitkeep                  # JSONL của từng lượt chạy (chưa có)
│   └── summary/.gitkeep              # CSV tổng hợp (chưa có)
└── report/README.md                 # Checklist bài báo khoa học và nguồn kết quả
```

Các tệp `.py` hiện chỉ có docstring/TODO, **không có hàm giả trả về kết quả**. Các thư mục `results` mới chỉ có `.gitkeep`; không có số liệu được tạo sẵn.

## 4. Dữ liệu và giao diện dự kiến

Một instance JSON nên có định dạng ổn định như sau (đây là **đặc tả dự kiến**, chưa có parser):

```json
{
  "id": "example-3-vertices",
  "vertices": 3,
  "edges": [[0, 1, 2], [1, 2, 1]],
  "source": "handwritten-example"
}
```

Đỉnh là `0..vertices-1`; mỗi cạnh `[u, v, weight]` là cạnh vô hướng với `u != v` và `weight >= 1`. Parser cần từ chối cạnh trùng lặp có trọng số mâu thuẫn, chỉ số ngoài miền và dữ liệu không hợp lệ. `solution_validator.py` kiểm tra mọi cạnh và trả giá trị màu lớn nhất của nghiệm. Với đồ thị không cạnh, nghiệm tối ưu có màu lớn nhất bằng `1` khi có ít nhất một đỉnh.

ZIP tài liệu chỉ chứa bài báo, **không có bộ instance benchmark**. `data/benchmark/` cần bổ sung tập đồ thị đủ lớn, nguồn tải, quyền sử dụng, cách chuyển định dạng và manifest kiểm tra tính lặp lại. Các ví dụ viết tay trong `data/examples/` chỉ dùng cho thử nhanh, không thay thế thực nghiệm lớn.

## 5. Quy trình thực nghiệm cần hoàn thiện

1. Cài dependencies SAT, OR-Tools, IBM và Gurobi phù hợp trong `pyproject.toml`; kiểm tra CP Optimizer executable và license thương mại trước khi chạy.
2. Chạy cùng tập instance, số lần lặp, hạn thời gian và điều kiện máy cho cả 8 cấu hình. Ghi rõ solver/version và seed; lưu kết quả từng lượt vào JSONL.
3. Kiểm tra nghiệm bằng `solution_validator.py` trước khi công nhận kết quả. Ghi riêng `OPTIMAL`, `FEASIBLE`, `INFEASIBLE`, `TIMEOUT`, `ERROR` và lý do.
4. Ghi `build_time_s`, `solve_time_s`, `wall_time_s`, số biến/clause hoặc ràng buộc, objective, cận tốt nhất và trạng thái chứng minh. Nếu đo RAM, dùng cùng chế độ cho mọi cấu hình và ghi cách đo.
5. Tổng hợp tỷ lệ chứng minh tối ưu, chất lượng nghiệm, thời gian và kích thước mô hình; không chỉ lấy trung bình trên các lượt giải được. Báo cáo cần nêu rõ cách xử lý timeout và lỗi license.
6. Viết báo cáo theo mẫu được giao, đặt link repo và dữ liệu thực nghiệm trong phần *Data Availability*. Nếu dùng `cnsplots` để vẽ, lưu cả script và dữ liệu nguồn của biểu đồ.

## 6. Tình trạng hiện tại

- Đã có: cấu trúc thư mục, tên file rõ nhiệm vụ và TODO theo từng phần.
- Chưa có: solver, parser, bộ dữ liệu benchmark, test thực thi, kết quả, biểu đồ hoặc báo cáo.
- Vì chưa có mã chạy được, **không dùng repo này để tuyên bố đã hoàn thành BTL2**.

Tham khảo chính: *SAT Encoding of Partial Ordering Models for Graph Coloring Problems* (SAT 2024, phần BCP); yêu cầu BTL2 và bộ paper do nhóm cung cấp. Khung tổ chức lấy ý tưởng từ repo BTL1 Sudoku của nhóm, còn mô hình và dữ liệu là riêng cho BCP.
