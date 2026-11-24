# Tổng hợp và chẩn đoán kết quả full

Nguồn: [JSONL gốc](../raw/coursework-217761d0ad0d-full.jsonl). SHA-256: `af35a9cc4aff9b8fc078c1c1e85c1ba3715b556a43b132491266e3be98b967dc`.

**429 lượt = 33 GEOM × 13 cấu hình × 1 lần lặp; seed 113, 1 worker, tìm kiếm 90.0s/lượt.**
Không giới hạn build. Đã kiểm tra độc lập toàn bộ nghiệm, checksum, ma trận và cận/optimum giữa các engine.

Kết quả sau khôi phục: **276 OPTIMAL, 59 FEASIBLE, 94 TIMEOUT, 0 ERROR**. Có 429 lượt có nghiệm hợp lệ.
Bộ gốc có 8 lượt crash; thống kê sau khôi phục không xóa lịch sử lỗi trong `recovery_history`.

## Chất lượng nghiệm trên đủ 33 đồ thị

Gap trong CSV là phần trăm so với nghiệm tốt nhất ghi nhận trên cùng đồ thị, không lấy trung bình objective thô để xếp hạng.

| Cấu hình | OPTIMAL/33 | FEASIBLE | TIMEOUT | Khớp nghiệm tốt nhất | Đổi backend | Đổi môi trường |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| sat-hybrid-incremental-binary | 27 | 0 | 6 | 27 | 0 | 3 |
| sat-order-incremental | 27 | 0 | 6 | 32 | 0 | 1 |
| sat-order-repeated | 27 | 0 | 6 | 31 | 0 | 1 |
| cp-sat | 26 | 7 | 0 | 31 | 0 | 0 |
| sat-hybrid-incremental | 26 | 0 | 7 | 27 | 0 | 1 |
| sat-hybrid-repeated | 26 | 0 | 7 | 28 | 0 | 2 |
| sat-order-incremental-binary | 26 | 0 | 7 | 26 | 0 | 0 |
| cplex-cp | 21 | 12 | 0 | 27 | 0 | 0 |
| sat-pairwise-incremental | 16 | 0 | 17 | 17 | 0 | 0 |
| gurobi-mip | 15 | 18 | 0 | 15 | 0 | 0 |
| sat-pairwise-incremental-binary | 14 | 0 | 19 | 16 | 0 | 0 |
| sat-pairwise-repeated | 14 | 0 | 19 | 17 | 0 | 0 |
| cplex-mip | 11 | 22 | 0 | 11 | 0 | 0 |

## Runtime trên tập đồ thị chung

Chỉ dùng **27 đồ thị × 13 cấu hình = 351 lượt** cho các cột `paired_*`.
Loại cùng các đồ thị có lượt đổi backend hoặc môi trường khỏi mọi cấu hình: GEOM100a, GEOM120b, GEOM70b, GEOM80b, GEOM90a, GEOM90b.

| Cấu hình | Lượt chung | OPTIMAL trong tập chung | Solve TB (s) | Build TB (s) | Wall TB (s) |
| --- | ---: | ---: | ---: | ---: | ---: |
| sat-order-repeated | 27 | 23 | 13.586 | 0.602 | 14.435 |
| sat-order-incremental | 27 | 23 | 13.655 | 0.043 | 13.947 |
| sat-hybrid-incremental | 27 | 23 | 13.793 | 0.077 | 14.136 |
| sat-hybrid-repeated | 27 | 23 | 13.818 | 2.138 | 16.239 |
| sat-order-incremental-binary | 27 | 23 | 13.930 | 0.042 | 14.233 |
| sat-hybrid-incremental-binary | 27 | 23 | 14.264 | 0.079 | 14.610 |
| cp-sat | 27 | 23 | 15.453 | 0.443 | 16.166 |
| cplex-cp | 27 | 20 | 27.689 | 0.503 | 28.465 |
| sat-pairwise-incremental | 27 | 16 | 41.395 | 0.267 | 41.929 |
| gurobi-mip | 27 | 15 | 43.254 | 0.294 | 43.810 |
| sat-pairwise-repeated | 27 | 14 | 43.757 | 4.913 | 48.929 |
| sat-pairwise-incremental-binary | 27 | 14 | 43.777 | 0.258 | 44.327 |
| cplex-mip | 27 | 11 | 57.264 | 0.132 | 57.645 |

Wall có thêm chi phí khởi động worker ở các lượt isolated; xem riêng solve/build khi phân tích.
Bảng theo backend tách cả OS và timeout policy, có số lượng đồ thị khác nhau giữa các nhóm; chỉ dùng để chẩn đoán, không xếp hạng trực tiếp các nhóm đó.

## Khôi phục và lỗi native

Backend SAT đang được chọn: {"m22": 297}. Có 8 lượt đổi môi trường; chúng được loại khỏi tập so sánh runtime chung. Lịch sử lỗi, kết quả thay thế và các lần dùng MiniSatGH trước đó vẫn nằm trong file gốc.

| Đồ thị | Cấu hình | Lý do | Backend mới | Trạng thái mới | Wall cũ → mới (s) |
| --- | --- | --- | --- | --- | ---: |
| GEOM100a | sat-order-repeated | minisat22_linux_rerun | m22 | TIMEOUT | 47.914 → 92.130 |
| GEOM120b | sat-order-incremental | minisat22_linux_rerun | m22 | TIMEOUT | 85.702 → 90.789 |
| GEOM100a | sat-hybrid-repeated | minisat22_linux_rerun | m22 | TIMEOUT | 36.094 → 94.251 |
| GEOM100a | sat-hybrid-incremental | minisat22_linux_rerun | m22 | TIMEOUT | 4.704 → 91.062 |
| GEOM70b | sat-hybrid-incremental-binary | minisat22_linux_rerun | m22 | OPTIMAL | 1.180 → 2.422 |
| GEOM80b | sat-hybrid-incremental-binary | minisat22_linux_rerun | m22 | OPTIMAL | 2.960 → 4.446 |
| GEOM90a | sat-hybrid-repeated | minisat22_linux_rerun | m22 | OPTIMAL | 13.461 → 7.103 |
| GEOM90b | sat-hybrid-incremental-binary | minisat22_linux_rerun | m22 | OPTIMAL | 29.651 → 63.856 |

## Các điểm cần lưu ý

- Đồ thị chưa được bất kỳ cấu hình nào chứng minh tối ưu: GEOM100a, GEOM100b, GEOM110a, GEOM110b, GEOM120a, GEOM120b.
- Có 8 lượt solve vượt mốc 90s hơn 1 giây; timeout native có thể dừng muộn, chi tiết trong JSON chẩn đoán.
- Chỉ có một lần lặp/seed: kết quả mô tả đợt này, chưa đủ để kết luận xếp hạng tổng quát.
- Không đo peak RSS của solver; không dùng tổng RAM máy để kết luận mức sử dụng bộ nhớ.
- Tổng adapter wall của các kết quả được chọn không phải thời gian từ lúc khởi chạy tới lúc hoàn tất; không cộng lại lượt lỗi hoặc thời gian sleep đã thay thế.

## Artifact của cùng đợt full

- [methods.csv](../summary/coursework-217761d0ad0d-full-methods.csv): 13 dòng dữ liệu.
- [instances.csv](../summary/coursework-217761d0ad0d-full-instances.csv): 33 dòng dữ liệu.
- [classes.csv](../summary/coursework-217761d0ad0d-full-classes.csv): 39 dòng dữ liệu.
- [backends.csv](../summary/coursework-217761d0ad0d-full-backends.csv): 18 dòng dữ liệu.
- [recoveries.csv](../summary/coursework-217761d0ad0d-full-recoveries.csv): 8 dòng dữ liệu.
- [Log kết quả đã kiểm tra](coursework-217761d0ad0d-full-verified.log): đủ các lượt được chọn, backend và môi trường thực tế.
- [Chẩn đoán JSON](coursework-217761d0ad0d-full-diagnostics.json): kết quả kiểm tra, lịch sử khôi phục và các giới hạn diễn giải.

Tạo lại từ repo: `.venv/Scripts/python.exe scripts/build_full_report.py`.
