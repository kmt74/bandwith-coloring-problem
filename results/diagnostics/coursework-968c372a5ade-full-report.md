# Tổng hợp và chẩn đoán kết quả full

Nguồn: [JSONL gốc](../raw/coursework-968c372a5ade-full.jsonl). SHA-256: `0397ce74f7ebff7aa5cfba21add5ca6398819d13bda1a5b17c2deab212856fd8`.

**429 lượt = 33 GEOM × 13 cấu hình × 1 lần lặp; seed 47, 1 worker, tìm kiếm 90.0s/lượt.**
Không giới hạn build. Đã kiểm tra độc lập toàn bộ nghiệm, checksum, ma trận và cận/optimum giữa các engine.

Kết quả sau khôi phục: **275 OPTIMAL, 61 FEASIBLE, 93 TIMEOUT, 0 ERROR**. Có 429 lượt có nghiệm hợp lệ.
Bộ gốc có 6 lượt crash; thống kê sau khôi phục không xóa lịch sử lỗi trong `recovery_history`.

## Chất lượng nghiệm trên đủ 33 đồ thị

Gap trong CSV là phần trăm so với nghiệm tốt nhất ghi nhận trên cùng đồ thị, không lấy trung bình objective thô để xếp hạng.

| Cấu hình | OPTIMAL/33 | FEASIBLE | TIMEOUT | Khớp nghiệm tốt nhất | Đổi backend | Đổi môi trường |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| sat-hybrid-incremental | 27 | 0 | 6 | 30 | 0 | 1 |
| sat-hybrid-incremental-binary | 27 | 0 | 6 | 28 | 0 | 2 |
| sat-hybrid-repeated | 27 | 0 | 6 | 32 | 0 | 0 |
| sat-order-incremental-binary | 27 | 0 | 6 | 28 | 0 | 0 |
| sat-order-repeated | 27 | 0 | 6 | 32 | 0 | 2 |
| sat-order-incremental | 26 | 0 | 7 | 33 | 0 | 1 |
| cp-sat | 25 | 8 | 0 | 28 | 0 | 0 |
| cplex-cp | 20 | 13 | 0 | 26 | 0 | 0 |
| gurobi-mip | 15 | 18 | 0 | 15 | 0 | 0 |
| sat-pairwise-incremental-binary | 15 | 0 | 18 | 15 | 0 | 0 |
| sat-pairwise-incremental | 14 | 0 | 19 | 20 | 0 | 0 |
| sat-pairwise-repeated | 14 | 0 | 19 | 19 | 0 | 0 |
| cplex-mip | 11 | 22 | 0 | 11 | 0 | 0 |

## Runtime trên tập đồ thị chung

Chỉ dùng **28 đồ thị × 13 cấu hình = 364 lượt** cho các cột `paired_*`.
Loại cùng các đồ thị có lượt đổi backend hoặc môi trường khỏi mọi cấu hình: GEOM100a, GEOM110b, GEOM80b, GEOM90a, GEOM90b.

| Cấu hình | Lượt chung | OPTIMAL trong tập chung | Solve TB (s) | Build TB (s) | Wall TB (s) |
| --- | ---: | ---: | ---: | ---: | ---: |
| sat-hybrid-repeated | 28 | 24 | 13.160 | 2.167 | 15.585 |
| sat-order-repeated | 28 | 24 | 13.226 | 0.719 | 14.213 |
| sat-hybrid-incremental | 28 | 24 | 13.231 | 0.083 | 13.557 |
| sat-order-incremental-binary | 28 | 24 | 13.273 | 0.049 | 13.552 |
| sat-hybrid-incremental-binary | 28 | 24 | 13.392 | 0.083 | 13.707 |
| sat-order-incremental | 28 | 24 | 13.577 | 0.043 | 13.888 |
| cp-sat | 28 | 23 | 18.198 | 0.503 | 18.991 |
| cplex-cp | 28 | 20 | 32.502 | 0.491 | 33.314 |
| sat-pairwise-incremental-binary | 28 | 15 | 44.393 | 0.271 | 44.916 |
| gurobi-mip | 28 | 15 | 46.122 | 0.316 | 46.736 |
| sat-pairwise-incremental | 28 | 14 | 45.595 | 0.276 | 46.190 |
| sat-pairwise-repeated | 28 | 14 | 45.629 | 5.655 | 51.569 |
| cplex-mip | 28 | 11 | 57.798 | 0.133 | 58.180 |

Wall có thêm chi phí khởi động worker ở các lượt isolated; xem riêng solve/build khi phân tích.
Bảng theo backend tách cả OS và timeout policy, có số lượng đồ thị khác nhau giữa các nhóm; chỉ dùng để chẩn đoán, không xếp hạng trực tiếp các nhóm đó.

## Khôi phục và lỗi native

Backend SAT đang được chọn: {"m22": 297}. Có 6 lượt đổi môi trường; chúng được loại khỏi tập so sánh runtime chung. Lịch sử lỗi, kết quả thay thế và các lần dùng MiniSatGH trước đó vẫn nằm trong file gốc.

| Đồ thị | Cấu hình | Lý do | Backend mới | Trạng thái mới | Wall cũ → mới (s) |
| --- | --- | --- | --- | --- | ---: |
| GEOM110b | sat-order-repeated | minisat22_linux_rerun | m22 | TIMEOUT | 88.368 → 94.229 |
| GEOM110b | sat-order-incremental | minisat22_linux_rerun | m22 | TIMEOUT | 61.902 → 90.561 |
| GEOM90b | sat-order-repeated | minisat22_linux_rerun | m22 | OPTIMAL | 55.045 → 28.441 |
| GEOM100a | sat-hybrid-incremental | minisat22_linux_rerun | m22 | TIMEOUT | 65.027 → 91.198 |
| GEOM80b | sat-hybrid-incremental-binary | minisat22_linux_rerun | m22 | OPTIMAL | 3.107 → 5.231 |
| GEOM90a | sat-hybrid-incremental-binary | minisat22_linux_rerun | m22 | OPTIMAL | 2.203 → 5.978 |

## Các điểm cần lưu ý

- Đồ thị chưa được bất kỳ cấu hình nào chứng minh tối ưu: GEOM100a, GEOM100b, GEOM110a, GEOM110b, GEOM120a, GEOM120b.
- Có 12 lượt solve vượt mốc 90s hơn 1 giây; timeout native có thể dừng muộn, chi tiết trong JSON chẩn đoán.
- Chỉ có một lần lặp/seed: kết quả mô tả đợt này, chưa đủ để kết luận xếp hạng tổng quát.
- Không đo peak RSS của solver; không dùng tổng RAM máy để kết luận mức sử dụng bộ nhớ.
- Tổng adapter wall của các kết quả được chọn không phải thời gian từ lúc khởi chạy tới lúc hoàn tất; không cộng lại lượt lỗi hoặc thời gian sleep đã thay thế.

## Artifact của cùng đợt full

- [methods.csv](../summary/coursework-968c372a5ade-full-methods.csv): 13 dòng dữ liệu.
- [instances.csv](../summary/coursework-968c372a5ade-full-instances.csv): 33 dòng dữ liệu.
- [classes.csv](../summary/coursework-968c372a5ade-full-classes.csv): 39 dòng dữ liệu.
- [backends.csv](../summary/coursework-968c372a5ade-full-backends.csv): 17 dòng dữ liệu.
- [recoveries.csv](../summary/coursework-968c372a5ade-full-recoveries.csv): 6 dòng dữ liệu.
- [Log kết quả đã kiểm tra](coursework-968c372a5ade-full-verified.log): đủ các lượt được chọn, backend và môi trường thực tế.
- [Chẩn đoán JSON](coursework-968c372a5ade-full-diagnostics.json): kết quả kiểm tra, lịch sử khôi phục và các giới hạn diễn giải.

Tạo lại từ repo: `.venv/Scripts/python.exe scripts/build_full_report.py`.
