# Kết quả cho thống kê

Các kết quả trong thư mục này được commit để mọi người có thể lấy từ nhánh
`main`. **Bộ `all-configs-geoms-verified` chỉ bao phủ 8 cấu hình ban đầu.**
Ma trận hiện tại là 16 SAT + 4 CP/MIP; không dùng bộ 264 lượt cũ làm số liệu
đầy đủ cho cả 20 cấu hình. Các lượt smoke mới được ghi và mô tả riêng.

Runner hiện mặc định chọn [52 đồ thị benchmark](../data/README.md) qua
`--data all` (33 GEOM + 5 MS-CAP + 14 random), ghi một JSONL chung và hai CSV.
Các artifact lịch sử bên dưới không tự mở rộng thành kết quả cho bộ dữ liệu mới.
Chạy `scripts/run_all.py --dry-run` để kiểm tra phạm vi trước thực nghiệm.

## Kiểm tra runtime và license trên máy Tiến

[Báo cáo ngày 16 tháng 11 năm 2026](diagnostics/license-check-20261116-5137fcb5/readiness-summary.json)
lưu kiểm tra môi trường và 11 lượt benchmark: 8 cấu hình ban đầu trên
GEOM20b đều OPTIMAL với objective 13; Gurobi, CPLEX MIP và CP Optimizer
chạy GEOM120b và trả nghiệm hợp lệ. CP Optimizer còn giải được mô hình
kiểm tra 1.100 biến. Không có lỗi engine hoặc license trong các lượt này.
Các file gốc nằm cùng thư mục diagnostics. Đây là chẩn đoán trước khi mở
rộng lên 16 SAT, không dùng làm số liệu so sánh hiệu năng hay bằng chứng
xác định nhãn Academic/Student của license.

## Kiểm tra tích hợp cho 20 cấu hình

Các file mới chạy mã commit `12f2383` trên máy Tiến, 1 worker, seed 42,
1 lần lặp, tuần tự qua `scripts/run_all.py --skip-setup`. Đây là kiểm tra
tích hợp ngắn, chưa phải thực nghiệm dài trên toàn bộ GEOM.

| File JSONL trong raw | Số lượt | Kết quả và ngân sách tìm kiếm |
| --- | ---: | --- |
| [sat16-examples-smoke.jsonl](raw/sat16-examples-smoke.jsonl) | 120 | 6 ví dụ × 20 cấu hình; tất cả OPTIMAL; 2 giây/lượt |
| [sat16-geom20b-smoke.jsonl](raw/sat16-geom20b-smoke.jsonl) | 20 | Tất cả OPTIMAL, objective 13; 2 giây/lượt |
| [sat16-geom120b-smoke.jsonl](raw/sat16-geom120b-smoke.jsonl) | 20 | 17 TIMEOUT, 3 FEASIBLE, tất cả có nghiệm; 0,1 giây/lượt |

Tất cả 160 lượt đều có nghiệm hợp lệ, 0 ERROR. Mỗi file có CSV tương ứng
`summary/<tên-file>-methods.csv` và `summary/<tên-file>-instances.csv`.
[sat16-smoke-validation.json](summary/sat16-smoke-validation.json) xác nhận
kiểm tra nghiệm, checksum, đủ ma trận và so sánh CSV với JSONL. Toàn bộ
233 test đã đạt. JSONL giữ metadata nguyên gốc, gồm `git_dirty=true` vì có
các artifact local chưa commit khi chạy. Không trộn smoke 0,1 giây với lượt
2 giây hoặc với bộ 264 lượt cũ để xếp hạng hiệu năng.

## Bộ 8 cấu hình ban đầu đã xác minh

| File | Nội dung |
| --- | --- |
| [raw/all-configs-geoms-verified.jsonl](raw/all-configs-geoms-verified.jsonl) | 264 lượt = 33 instance GEOM x 8 cấu hình; mỗi dòng là một lượt |
| [summary/all-configs-geoms-verified-methods.csv](summary/all-configs-geoms-verified-methods.csv) | 8 dòng tổng hợp theo cấu hình |
| [summary/all-configs-geoms-verified-instances.csv](summary/all-configs-geoms-verified-instances.csv) | 264 dòng theo instance và cấu hình |
| [summary/all-configs-validation.json](summary/all-configs-validation.json) | Xác nhận kiểm tra nghiệm, checksum và cận giữa các solver |
| [raw/environment-full-runtime.json](raw/environment-full-runtime.json) | Máy, phiên bản package, trạng thái engine và checksum runtime IBM |

Thông số: **1 lần lặp, 1 giây tìm kiếm/lượt, seed 42, 1 worker**, chạy tuần
tự trên máy Tiến. Dựng mô hình nằm ngoài ngân sách tìm kiếm; xem riêng
`build_time_s`, `solve_time_s` và `wall_time_s`. Tổng wall time các adapter
là 886.842 giây. Đây là lượt kiểm tra tích hợp ngắn, chưa phải thực nghiệm
dài nhiều lần lặp để đưa ra kết luận xếp hạng cuối cùng.

Kết quả: **93 OPTIMAL, 97 FEASIBLE, 74 TIMEOUT, 0 ERROR**. Cả 264 lượt đều
có nghiệm qua validator. TIMEOUT ở bộ này vẫn có incumbent hợp lệ; không
được tính TIMEOUT thành OPTIMAL. Giữ mọi lượt trong mẫu số proof rate.

Mỗi JSONL lưu coloring, objective, best bound, trạng thái, thời gian, kích
thước mô hình, seed, limit, checksum instance và môi trường. Các đường dẫn
`instance_path`/runtime là thông tin máy gốc; trên máy khác, tìm instance
bằng `instance_id` trong `data/benchmark/`. Màu đánh số từ 1, đỉnh từ 0;
khóa đỉnh trong JSON coloring là chuỗi do định dạng JSON.

Metadata ghi `git_commit=b190fc4...`, `git_dirty=true` vì thực nghiệm diễn
ra trước khi tạo commit triển khai. Mã triển khai sau đó được lưu tại
commit `662c9e6`. Metadata gốc được giữ nguyên, không đổi thành commit mới.

## Tái tạo bảng thống kê

Sau khi cài môi trường theo README gốc:

```powershell
.venv/Scripts/python.exe scripts/summarize_results.py --input results/raw/all-configs-geoms-verified.jsonl --output results/summary/recomputed-methods.csv
.venv/Scripts/python.exe scripts/summarize_results.py --input results/raw/all-configs-geoms-verified.jsonl --group-by instance --output results/summary/recomputed-instances.csv
```

CSV giữ riêng từng trạng thái, số lượt có incumbent và loại lỗi. Peak RSS
để trống vì chưa đo; `ram_bytes` trong metadata là dung lượng RAM máy.
Chọn tên CSV mới vì script bảo vệ file đã tồn tại.

## Lịch sử kiểm tra bổ sung

Không gộp tất cả `raw/*.jsonl` thành một tập thống kê: các file sau là những
lượt chạy thử riêng, có instance/cấu hình trùng nhau và có lượt chưa đầy đủ.

| File JSONL trong `raw/` | Số lượt | Phạm vi và tình trạng |
| --- | ---: | --- |
| `all-configs-default-setup.jsonl` | 8 | Kiểm tra lệnh đầy đủ có setup trên GEOM20b; cả 8 OPTIMAL |
| `all-geom20b-integration.jsonl` | 8 | Kiểm tra tích hợp GEOM20b; cả 8 OPTIMAL |
| `all-examples-integration.jsonl` | 48 | 6 ví dụ viết tay x 8 cấu hình; cả 48 OPTIMAL |
| `all-pipeline-smoke.jsonl` | 48 | Kiểm tra pipeline trên 6 ví dụ; cả 48 OPTIMAL |
| `cp-sat-kmt-verified.jsonl` | 33 | Lượt CP-SAT trước đó, 3 giây; 18 OPTIMAL, 15 FEASIBLE |
| `cp-sat-kmt.jsonl` | 33 | Lượt CP-SAT ban đầu, 3 giây; 20 OPTIMAL, 13 FEASIBLE; trước khi chuẩn hóa LF |
| `all-geoms-kmt.jsonl` | 32 | Lượt bị dừng, chỉ có 4 instance; 4 ERROR do runtime Community trước khi nâng Studio |
| `all-triangle-integration.jsonl` | 8 | Kiểm tra lúc đang phát triển; có 1 lỗi tham số CP Optimizer, sau đó đã sửa |
| `check-current-all-74806449.jsonl` | 8 | Kiểm tra trước khi triển khai đủ adapter; 7 NOT_IMPLEMENTED, 1 FEASIBLE |

Các CSV smoke trong `summary/` tương ứng với các lượt kiểm tra này.
`environment-kmt.json` và `environment-all-configs.json` là các kiểm tra
môi trường cũ; `cplex-capacity-probe.log` là log thử runtime Studio. Không
dùng những file này thay cho bộ đầy đủ và môi trường cuối ở bảng đầu.
