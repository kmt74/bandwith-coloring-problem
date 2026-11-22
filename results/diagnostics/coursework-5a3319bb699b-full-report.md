# Tổng hợp và chẩn đoán kết quả full

Nguồn: [JSONL gốc](../raw/coursework-5a3319bb699b-full.jsonl). SHA-256: `4bd4700e1af45f6272e3c81cc0d7fd4d493a10f273878b31a89063c5c5bf10de`.

**429 lượt = 33 GEOM × 13 cấu hình × 1 lần lặp; seed 47, 1 worker, tìm kiếm 90.0s/lượt.**
Không giới hạn build. Đã kiểm tra độc lập toàn bộ nghiệm, checksum, ma trận và cận/optimum giữa các engine.

Kết quả sau khôi phục: **268 OPTIMAL, 65 FEASIBLE, 96 TIMEOUT, 0 ERROR**. Có 429 lượt có nghiệm hợp lệ.
Bộ gốc có 4 lượt crash; thống kê sau khôi phục không xóa lịch sử lỗi trong `recovery_history`.

## Chất lượng nghiệm trên đủ 33 đồ thị

Gap trong CSV là phần trăm so với nghiệm tốt nhất ghi nhận trên cùng đồ thị, không lấy trung bình objective thô để xếp hạng.

| Cấu hình | OPTIMAL/33 | FEASIBLE | TIMEOUT | Khớp nghiệm tốt nhất | Đổi backend | Đổi môi trường |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| sat-order-incremental | 27 | 0 | 6 | 27 | 0 | 0 |
| sat-order-repeated | 27 | 0 | 6 | 33 | 0 | 1 |
| sat-hybrid-incremental | 26 | 0 | 7 | 30 | 0 | 1 |
| sat-hybrid-incremental-binary | 26 | 0 | 7 | 26 | 0 | 2 |
| sat-hybrid-repeated | 26 | 0 | 7 | 30 | 0 | 0 |
| sat-order-incremental-binary | 26 | 0 | 7 | 27 | 0 | 0 |
| cp-sat | 25 | 8 | 0 | 28 | 0 | 0 |
| cplex-cp | 19 | 14 | 0 | 25 | 0 | 0 |
| sat-pairwise-incremental | 15 | 0 | 18 | 19 | 0 | 0 |
| sat-pairwise-incremental-binary | 14 | 0 | 19 | 15 | 0 | 0 |
| sat-pairwise-repeated | 14 | 0 | 19 | 16 | 0 | 0 |
| gurobi-mip | 13 | 20 | 0 | 13 | 0 | 0 |
| cplex-mip | 10 | 23 | 0 | 10 | 0 | 0 |

## Runtime trên tập đồ thị chung

Chỉ dùng **29 đồ thị × 13 cấu hình = 377 lượt** cho các cột `paired_*`.
Loại cùng các đồ thị có lượt đổi backend hoặc môi trường khỏi mọi cấu hình: GEOM100a, GEOM80b, GEOM90a, GEOM90b.

| Cấu hình | Lượt chung | OPTIMAL trong tập chung | Solve TB (s) | Build TB (s) | Wall TB (s) |
| --- | ---: | ---: | ---: | ---: | ---: |
| sat-hybrid-repeated | 29 | 24 | 15.961 | 3.613 | 19.931 |
| sat-hybrid-incremental | 29 | 24 | 16.058 | 0.097 | 16.466 |
| sat-order-incremental-binary | 29 | 24 | 16.087 | 0.054 | 16.456 |
| sat-hybrid-incremental-binary | 29 | 24 | 16.415 | 0.094 | 16.798 |
| sat-order-repeated | 29 | 24 | 16.439 | 2.040 | 18.517 |
| sat-order-incremental | 29 | 24 | 16.773 | 0.141 | 16.961 |
| cp-sat | 29 | 23 | 22.047 | 0.181 | 22.229 |
| cplex-cp | 29 | 19 | 36.027 | 0.236 | 36.264 |
| sat-pairwise-incremental | 29 | 15 | 47.083 | 0.885 | 48.044 |
| sat-pairwise-repeated | 29 | 14 | 47.338 | 12.069 | 59.466 |
| sat-pairwise-incremental-binary | 29 | 14 | 47.436 | 0.355 | 48.269 |
| gurobi-mip | 29 | 13 | 52.518 | 1.387 | 53.944 |
| cplex-mip | 29 | 10 | 63.641 | 0.264 | 63.913 |

Wall có thêm chi phí khởi động worker ở các lượt isolated; xem riêng solve/build khi phân tích.
Bảng theo backend tách cả OS và timeout policy, có số lượng đồ thị khác nhau giữa các nhóm; chỉ dùng để chẩn đoán, không xếp hạng trực tiếp các nhóm đó.

## Khôi phục và lỗi native

Backend SAT đang được chọn: {"m22": 297}. Có 4 lượt đổi môi trường; chúng được loại khỏi tập so sánh runtime chung. Lịch sử lỗi, kết quả thay thế và các lần dùng MiniSatGH trước đó vẫn nằm trong file gốc.

| Đồ thị | Cấu hình | Lý do | Backend mới | Trạng thái mới | Wall cũ → mới (s) |
| --- | --- | --- | --- | --- | ---: |
| GEOM90b | sat-order-repeated | minisat22_linux_rerun | m22 | OPTIMAL | 26.225 → 28.140 |
| GEOM100a | sat-hybrid-incremental | minisat22_linux_rerun | m22 | TIMEOUT | 72.992 → 91.010 |
| GEOM110b | sat-hybrid-incremental | system_standby_contaminated_timing | m22 | TIMEOUT | 23283.278 → 90.608 |
| GEOM80b | sat-hybrid-incremental-binary | minisat22_linux_rerun | m22 | OPTIMAL | 2.925 → 6.040 |
| GEOM90a | sat-hybrid-incremental-binary | minisat22_linux_rerun | m22 | OPTIMAL | 2.242 → 7.022 |

## Các điểm cần lưu ý

- Đồ thị chưa được bất kỳ cấu hình nào chứng minh tối ưu: GEOM100a, GEOM100b, GEOM110a, GEOM110b, GEOM120a, GEOM120b.
- Có 12 lượt solve vượt mốc 90s hơn 1 giây; timeout native có thể dừng muộn, chi tiết trong JSON chẩn đoán.
- Chỉ có một lần lặp/seed: kết quả mô tả đợt này, chưa đủ để kết luận xếp hạng tổng quát.
- Không đo peak RSS của solver; không dùng tổng RAM máy để kết luận mức sử dụng bộ nhớ.
- Tổng adapter wall của các kết quả được chọn không phải thời gian từ lúc khởi chạy tới lúc hoàn tất; không cộng lại lượt lỗi hoặc thời gian sleep đã thay thế.

## Artifact của cùng đợt full

- [methods.csv](../summary/coursework-5a3319bb699b-full-methods.csv): 13 dòng dữ liệu.
- [instances.csv](../summary/coursework-5a3319bb699b-full-instances.csv): 33 dòng dữ liệu.
- [classes.csv](../summary/coursework-5a3319bb699b-full-classes.csv): 39 dòng dữ liệu.
- [backends.csv](../summary/coursework-5a3319bb699b-full-backends.csv): 17 dòng dữ liệu.
- [recoveries.csv](../summary/coursework-5a3319bb699b-full-recoveries.csv): 5 dòng dữ liệu.
- [Log kết quả đã kiểm tra](coursework-5a3319bb699b-full-verified.log): đủ các lượt được chọn, backend và môi trường thực tế.
- [Chẩn đoán JSON](coursework-5a3319bb699b-full-diagnostics.json): kết quả kiểm tra, lịch sử khôi phục và các giới hạn diễn giải.

Tạo lại từ repo: `.venv/Scripts/python.exe scripts/build_full_report.py`.
