# Phân công nhóm

Thành viên: **Tiến**, **Nghĩa**, **Thắng**. Mọi lượt chạy benchmark chính thức chỉ thực hiện trên **máy của Tiến** để kết quả nhất quán. Máy của Nghĩa và Thắng chỉ dùng để phát triển và kiểm tra đúng/sai trên đồ thị nhỏ, không lấy số liệu thời gian từ đó.

## Tiến: nền tảng, môi trường và chạy benchmark

| File / việc | Nội dung |
| --- | --- |
| `src/bcp_bench/weighted_graph.py` | Parser JSON, từ chối cạnh trùng trọng số mâu thuẫn, chỉ số ngoài miền, dữ liệu sai |
| `src/bcp_bench/solution_validator.py` | Kiểm tra mọi cạnh, trả về màu lớn nhất |
| `src/bcp_bench/color_bounds.py` | Nghiệm tham lam (cận trên), cận dưới an toàn |
| `src/bcp_bench/solvers/result_types.py` | Hợp đồng kết quả chung: `OPTIMAL`/`FEASIBLE`/`INFEASIBLE`/`TIMEOUT`/`ERROR`, số đo thời gian |
| `src/bcp_bench/benchmark.py` | Điều phối chạy, ghi JSONL |
| `scripts/run_benchmark.py`, `scripts/check_environment.py` | CLI chạy, kiểm tra package/executable/license |
| `tests/test_graph_and_validator.py`, `tests/test_benchmark.py` | Test tương ứng |
| `data/examples/`, `data/benchmark*/` | 6 ví dụ nhỏ; 51 benchmark gồm GEOM, MS-CAP và random; nguồn, license, manifest |
| Môi trường | Cài và kích hoạt license CPLEX, CP Optimizer, Gurobi sớm; chạy toàn bộ benchmark |

## Nghĩa: SAT (4 cấu hình) và tổng hợp kết quả

| File / việc | Nội dung |
| --- | --- |
| `src/bcp_bench/sat_encodings/pairwise_assignment.py` | Biến `x[v,i]`, pairwise AMO, clause cấm cặp màu |
| `src/bcp_bench/sat_encodings/order_threshold.py` | Biến `y[v,i]`, đơn điệu, ràng buộc khoảng cách theo paper, xử lý biên |
| `src/bcp_bench/sat_encodings/sequential_assignment.py` | Assignment với AMO tuần tự Sinz, giữ nguyên clause cạnh baseline |
| `src/bcp_bench/sat_encodings/hybrid_assignment_order.py` | Kết hợp x và y qua channeling, clause khoảng cách tối đa ba literal |
| `src/bcp_bench/solvers/sat_repeated.py` | Dựng lại CNF và solver cho từng mức màu |
| `src/bcp_bench/solvers/sat_incremental.py` | Một solver, đổi mức màu bằng assumptions |
| `tests/test_sat_encodings.py`, `tests/test_sat_search.py` | So CNF với vét cạn, repeated và incremental cho cùng optimum |
| `scripts/summarize_results.py` | Tổng hợp JSONL thành CSV/bảng (làm sớm bằng JSONL giả) |

## Thắng: CP/MIP (4 cấu hình) và báo cáo

| File / việc | Nội dung |
| --- | --- |
| `src/bcp_bench/solvers/ortools_cp_sat.py` | OR-Tools CP-SAT |
| `src/bcp_bench/solvers/cplex_cp.py` | IBM CP Optimizer |
| `src/bcp_bench/solvers/cplex_mip.py` | CPLEX MIP |
| `src/bcp_bench/solvers/gurobi_mip.py` | Gurobi MIP, cùng mô hình toán học với CPLEX MIP |
| `tests/test_exact_solvers.py` | Đối chiếu các solver với nhau |
| `report/` | Báo cáo theo mẫu, biểu đồ và script vẽ |

## Thứ tự làm

1. **Giai đoạn 1:** Tiến chốt giao diện `weighted_graph.py` và `result_types.py` (1–2 ngày), đồng thời cài môi trường và license.
2. **Giai đoạn 2:** Mỗi người làm phần của mình kèm test, trên nhánh riêng (`tien/foundation`, `nghia/sat`, `thang/cp-mip`).
3. **Giai đoạn 3:** Chốt bộ instance và timeout, rồi Tiến chạy cả 8 cấu hình. Nghĩa tổng hợp bảng, Thắng vẽ biểu đồ.
4. **Giai đoạn 4:** Viết báo cáo. Tiến viết dữ liệu và quy trình, Nghĩa viết SAT encoding, Thắng viết CP/MIP và kết quả.

## Checklist chạy benchmark (máy Tiến)

Tình trạng triển khai trên `kmt`: nền tảng, 16 cấu hình SAT (4 encoding ×
repeated/incremental × descending/binary), 4 cấu hình CP/MIP, test và tổng
hợp CSV. `run_all.py` mặc định chọn toàn bộ 51 đồ thị benchmark; dùng
`--dry-run` để xem danh sách/số lượt. Ma trận trong `report/sat_expansion_plan.md`. Kiểm tra lịch sử
33 instance x 8 cấu hình, một lần lặp và 1 giây tìm kiếm/lượt đã hoàn tất:
264 kết quả có nghiệm hợp lệ, không có lỗi. Quy trình và bảng đếm trạng thái
nằm trong `report/experiment_protocol.md`. Checklist dưới đây vẫn áp dụng
cho lượt thực nghiệm chính thức dài hơn và báo cáo theo mẫu môn học.

- [ ] Ghi cấu hình máy (CPU, RAM, OS) và phiên bản solver vào JSONL và báo cáo
- [ ] Dùng cùng số luồng cho mọi cấu hình (giới hạn Gurobi/CPLEX cho công bằng với SAT)
- [ ] Chạy tuần tự, không song song
- [ ] Đóng các chương trình khác, tắt sleep/hibernate
- [ ] Đặt thư mục kết quả ngoài OneDrive hoặc tạm dừng đồng bộ OneDrive lúc chạy
- [ ] Chốt bộ instance, timeout, số lần lặp và seed trước khi chạy
- [ ] Kiểm tra mọi nghiệm bằng `solution_validator.py` trước khi công nhận
