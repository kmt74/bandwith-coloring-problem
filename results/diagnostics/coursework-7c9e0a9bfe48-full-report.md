# Tổng hợp và chẩn đoán kết quả full

Nguồn: [JSONL gốc](../raw/coursework-7c9e0a9bfe48-full.jsonl). SHA-256: `c462fea1811b086544500feb035fbe118de5714fd60df15f98526f50f7c54429`.

**429 lượt = 33 GEOM × 13 cấu hình × 1 lần lặp; seed 74, 1 worker, tìm kiếm 90.0s/lượt.**
Không giới hạn build. Đã kiểm tra độc lập toàn bộ nghiệm, checksum, ma trận và cận/optimum giữa các engine.

Kết quả sau khôi phục: **262 OPTIMAL, 70 FEASIBLE, 97 TIMEOUT, 0 ERROR**. Có 429 lượt có nghiệm hợp lệ.
Bộ gốc có 2 lượt crash; thống kê sau khôi phục không xóa lịch sử lỗi trong `recovery_history`.

## Chất lượng nghiệm trên đủ 33 đồ thị

Gap trong CSV là phần trăm so với nghiệm tốt nhất ghi nhận trên cùng đồ thị, không lấy trung bình objective thô để xếp hạng.

| Cấu hình | OPTIMAL/33 | FEASIBLE | TIMEOUT | Khớp nghiệm tốt nhất | Đổi backend | Đổi môi trường |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| sat-hybrid-repeated | 27 | 0 | 6 | 33 | 0 | 0 |
| sat-order-incremental-binary | 27 | 0 | 6 | 27 | 0 | 1 |
| sat-hybrid-incremental | 26 | 0 | 7 | 31 | 0 | 0 |
| sat-hybrid-incremental-binary | 26 | 0 | 7 | 26 | 0 | 0 |
| sat-order-incremental | 26 | 0 | 7 | 32 | 0 | 0 |
| sat-order-repeated | 26 | 0 | 7 | 31 | 0 | 1 |
| cp-sat | 23 | 10 | 0 | 27 | 0 | 0 |
| cplex-cp | 17 | 16 | 0 | 27 | 0 | 0 |
| sat-pairwise-incremental | 14 | 0 | 19 | 16 | 0 | 0 |
| sat-pairwise-incremental-binary | 14 | 0 | 19 | 16 | 0 | 0 |
| sat-pairwise-repeated | 14 | 0 | 19 | 17 | 0 | 0 |
| gurobi-mip | 13 | 20 | 0 | 14 | 0 | 0 |
| cplex-mip | 9 | 24 | 0 | 10 | 0 | 0 |

## Runtime trên tập đồ thị chung

Chỉ dùng **31 đồ thị × 13 cấu hình = 403 lượt** cho các cột `paired_*`.
Loại cùng các đồ thị có lượt đổi backend hoặc môi trường khỏi mọi cấu hình: GEOM100a, GEOM80b.

| Cấu hình | Lượt chung | OPTIMAL trong tập chung | Solve TB (s) | Build TB (s) | Wall TB (s) |
| --- | ---: | ---: | ---: | ---: | ---: |
| sat-order-incremental-binary | 31 | 26 | 17.443 | 0.046 | 17.732 |
| sat-hybrid-repeated | 31 | 26 | 17.820 | 2.231 | 20.324 |
| sat-order-repeated | 31 | 25 | 17.923 | 2.001 | 20.417 |
| sat-hybrid-incremental-binary | 31 | 25 | 18.221 | 0.084 | 18.541 |
| sat-hybrid-incremental | 31 | 25 | 18.255 | 0.087 | 18.613 |
| sat-order-incremental | 31 | 25 | 18.491 | 0.077 | 19.060 |
| cp-sat | 31 | 23 | 26.243 | 1.087 | 27.961 |
| cplex-cp | 31 | 17 | 42.624 | 1.103 | 44.386 |
| sat-pairwise-repeated | 31 | 14 | 50.373 | 20.903 | 71.873 |
| sat-pairwise-incremental-binary | 31 | 14 | 50.572 | 0.320 | 51.192 |
| sat-pairwise-incremental | 31 | 14 | 51.191 | 0.440 | 52.260 |
| gurobi-mip | 31 | 13 | 56.815 | 0.456 | 57.838 |
| cplex-mip | 31 | 9 | 67.456 | 0.246 | 68.220 |

Wall có thêm chi phí khởi động worker ở các lượt isolated; xem riêng solve/build khi phân tích.
Bảng theo backend tách cả OS và timeout policy, có số lượng đồ thị khác nhau giữa các nhóm; chỉ dùng để chẩn đoán, không xếp hạng trực tiếp các nhóm đó.

## Khôi phục và lỗi native

Backend SAT đang được chọn: {"m22": 297}. Có 2 lượt đổi môi trường; chúng được loại khỏi tập so sánh runtime chung. Lịch sử lỗi, kết quả thay thế và các lần dùng MiniSatGH trước đó vẫn nằm trong file gốc.

| Đồ thị | Cấu hình | Lý do | Backend mới | Trạng thái mới | Wall cũ → mới (s) |
| --- | --- | --- | --- | --- | ---: |
| GEOM100a | sat-order-repeated | minisat22_linux_rerun | m22 | TIMEOUT | 10.602 → 92.835 |
| GEOM120a | cplex-mip | system_standby_contaminated_timing | cplex-mip | FEASIBLE | 3396.667 → 95.428 |
| GEOM80 | gurobi-mip | system_standby_contaminated_timing | gurobi-mip | OPTIMAL | 88.324 → 82.125 |
| GEOM80a | sat-pairwise-incremental | system_standby_contaminated_timing | m22 | TIMEOUT | 91.948 → 90.872 |
| GEOM80a | sat-order-repeated | system_standby_contaminated_timing | m22 | OPTIMAL | 4.573 → 4.244 |
| GEOM80a | sat-order-incremental | system_standby_contaminated_timing | m22 | OPTIMAL | 8.044 → 9.479 |
| GEOM80a | cplex-cp | system_standby_contaminated_timing | cplex-cp | FEASIBLE | 107.979 → 91.410 |
| GEOM80a | cplex-mip | system_standby_contaminated_timing | cplex-mip | FEASIBLE | 780.982 → 92.023 |
| GEOM80a | gurobi-mip | system_standby_contaminated_timing | gurobi-mip | FEASIBLE | 93.306 → 90.744 |
| GEOM80b | cplex-mip | system_standby_contaminated_timing | cplex-mip | FEASIBLE | 93.256 → 92.226 |
| GEOM90 | sat-pairwise-repeated | system_standby_contaminated_timing | m22 | TIMEOUT | 92.302 → 91.456 |
| GEOM90 | cplex-mip | system_standby_contaminated_timing | cplex-mip | FEASIBLE | 223.410 → 90.460 |
| GEOM90a | sat-pairwise-incremental | system_standby_contaminated_timing | m22 | TIMEOUT | 91.299 → 91.081 |
| GEOM90a | sat-order-repeated | system_standby_contaminated_timing | m22 | OPTIMAL | 182.850 → 9.683 |
| GEOM90a | gurobi-mip | system_standby_contaminated_timing | gurobi-mip | FEASIBLE | 135.778 → 90.941 |
| GEOM90b | sat-pairwise-repeated | system_standby_contaminated_timing | m22 | TIMEOUT | 169.978 → 119.688 |
| GEOM90b | sat-order-repeated | system_standby_contaminated_timing | m22 | TIMEOUT | 93.946 → 92.074 |
| GEOM90b | sat-order-incremental | system_standby_contaminated_timing | m22 | TIMEOUT | 90.527 → 90.379 |
| GEOM80b | sat-order-incremental-binary | minisat22_linux_rerun | m22 | OPTIMAL | 2.505 → 3.996 |

## Các điểm cần lưu ý

- Đồ thị chưa được bất kỳ cấu hình nào chứng minh tối ưu: GEOM100a, GEOM100b, GEOM110a, GEOM110b, GEOM120a, GEOM120b.
- Có 15 lượt solve vượt mốc 90s hơn 1 giây; timeout native có thể dừng muộn, chi tiết trong JSON chẩn đoán.
- Chỉ có một lần lặp/seed: kết quả mô tả đợt này, chưa đủ để kết luận xếp hạng tổng quát.
- Không đo peak RSS của solver; không dùng tổng RAM máy để kết luận mức sử dụng bộ nhớ.
- Tổng adapter wall của các kết quả được chọn không phải thời gian từ lúc khởi chạy tới lúc hoàn tất; không cộng lại lượt lỗi hoặc thời gian sleep đã thay thế.

## Artifact của cùng đợt full

- [methods.csv](../summary/coursework-7c9e0a9bfe48-full-methods.csv): 13 dòng dữ liệu.
- [instances.csv](../summary/coursework-7c9e0a9bfe48-full-instances.csv): 33 dòng dữ liệu.
- [classes.csv](../summary/coursework-7c9e0a9bfe48-full-classes.csv): 39 dòng dữ liệu.
- [backends.csv](../summary/coursework-7c9e0a9bfe48-full-backends.csv): 15 dòng dữ liệu.
- [recoveries.csv](../summary/coursework-7c9e0a9bfe48-full-recoveries.csv): 19 dòng dữ liệu.
- [Log kết quả đã kiểm tra](coursework-7c9e0a9bfe48-full-verified.log): đủ các lượt được chọn, backend và môi trường thực tế.
- [Chẩn đoán JSON](coursework-7c9e0a9bfe48-full-diagnostics.json): kết quả kiểm tra, lịch sử khôi phục và các giới hạn diễn giải.

Tạo lại từ repo: `.venv/Scripts/python.exe scripts/build_full_report.py`.
