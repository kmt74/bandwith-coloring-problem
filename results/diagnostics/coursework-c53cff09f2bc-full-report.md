# Tổng hợp và chẩn đoán kết quả full

Nguồn: [JSONL gốc](../raw/coursework-c53cff09f2bc-full.jsonl). SHA-256: `c69556dfa1864300c93cbdd29e3cc9e7c901c66f9a76a56389f74a90d5ea9e12`.

**429 lượt = 33 GEOM × 13 cấu hình × 1 lần lặp; seed 36, 1 worker, tìm kiếm 90.0s/lượt.**
Không giới hạn build. Đã kiểm tra độc lập toàn bộ nghiệm, checksum, ma trận và cận/optimum giữa các engine.

Kết quả sau khôi phục: **267 OPTIMAL, 66 FEASIBLE, 96 TIMEOUT, 0 ERROR**. Có 429 lượt có nghiệm hợp lệ.
Bộ gốc có 4 lượt crash; thống kê sau khôi phục không xóa lịch sử lỗi trong `recovery_history`.

## Chất lượng nghiệm trên đủ 33 đồ thị

Gap trong CSV là phần trăm so với nghiệm tốt nhất ghi nhận trên cùng đồ thị, không lấy trung bình objective thô để xếp hạng.

| Cấu hình | OPTIMAL/33 | FEASIBLE | TIMEOUT | Khớp nghiệm tốt nhất | Đổi backend | Đổi môi trường |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| sat-order-incremental | 27 | 0 | 6 | 28 | 0 | 1 |
| sat-order-repeated | 27 | 0 | 6 | 27 | 0 | 0 |
| cp-sat | 26 | 7 | 0 | 27 | 0 | 0 |
| sat-hybrid-incremental | 26 | 0 | 7 | 29 | 0 | 0 |
| sat-hybrid-incremental-binary | 26 | 0 | 7 | 27 | 0 | 1 |
| sat-hybrid-repeated | 26 | 0 | 7 | 32 | 0 | 1 |
| sat-order-incremental-binary | 26 | 0 | 7 | 27 | 0 | 1 |
| cplex-cp | 17 | 16 | 0 | 25 | 0 | 0 |
| sat-pairwise-repeated | 15 | 0 | 18 | 18 | 0 | 0 |
| gurobi-mip | 14 | 19 | 0 | 15 | 0 | 0 |
| sat-pairwise-incremental | 14 | 0 | 19 | 18 | 0 | 0 |
| sat-pairwise-incremental-binary | 14 | 0 | 19 | 16 | 0 | 0 |
| cplex-mip | 9 | 24 | 0 | 9 | 0 | 0 |

## Runtime trên tập đồ thị chung

Chỉ dùng **29 đồ thị × 13 cấu hình = 377 lượt** cho các cột `paired_*`.
Loại cùng các đồ thị có lượt đổi backend hoặc môi trường khỏi mọi cấu hình: GEOM120b, GEOM70a, GEOM90a, GEOM90b.

| Cấu hình | Lượt chung | OPTIMAL trong tập chung | Solve TB (s) | Build TB (s) | Wall TB (s) |
| --- | ---: | ---: | ---: | ---: | ---: |
| sat-order-incremental-binary | 29 | 24 | 16.178 | 0.044 | 16.461 |
| sat-hybrid-repeated | 29 | 24 | 16.213 | 1.519 | 17.991 |
| sat-order-repeated | 29 | 24 | 16.216 | 1.668 | 18.422 |
| sat-hybrid-incremental | 29 | 24 | 16.260 | 0.082 | 16.594 |
| sat-hybrid-incremental-binary | 29 | 24 | 16.439 | 0.083 | 16.758 |
| sat-order-incremental | 29 | 24 | 16.597 | 0.082 | 17.229 |
| cp-sat | 29 | 24 | 20.986 | 1.316 | 22.915 |
| cplex-cp | 29 | 17 | 38.842 | 1.339 | 40.811 |
| sat-pairwise-repeated | 29 | 15 | 47.605 | 19.228 | 67.440 |
| sat-pairwise-incremental-binary | 29 | 14 | 47.724 | 0.275 | 48.296 |
| sat-pairwise-incremental | 29 | 14 | 50.535 | 0.412 | 51.561 |
| gurobi-mip | 29 | 14 | 54.408 | 0.475 | 55.484 |
| cplex-mip | 29 | 9 | 65.968 | 0.218 | 66.696 |

Wall có thêm chi phí khởi động worker ở các lượt isolated; xem riêng solve/build khi phân tích.
Bảng theo backend tách cả OS và timeout policy, có số lượng đồ thị khác nhau giữa các nhóm; chỉ dùng để chẩn đoán, không xếp hạng trực tiếp các nhóm đó.

## Khôi phục và lỗi native

Backend SAT đang được chọn: {"m22": 297}. Có 4 lượt đổi môi trường; chúng được loại khỏi tập so sánh runtime chung. Lịch sử lỗi, kết quả thay thế và các lần dùng MiniSatGH trước đó vẫn nằm trong file gốc.

| Đồ thị | Cấu hình | Lý do | Backend mới | Trạng thái mới | Wall cũ → mới (s) |
| --- | --- | --- | --- | --- | ---: |
| GEOM80a | sat-pairwise-incremental | system_standby_contaminated_timing | m22 | TIMEOUT | 33392.163 → 90.819 |
| GEOM90b | sat-order-incremental | minisat22_linux_rerun | m22 | OPTIMAL | 19.961 → 32.184 |
| GEOM120b | sat-order-incremental-binary | minisat22_linux_rerun | m22 | TIMEOUT | 15.016 → 90.759 |
| GEOM70a | sat-hybrid-incremental-binary | minisat22_linux_rerun | m22 | OPTIMAL | 1.369 → 3.086 |
| GEOM90a | sat-hybrid-repeated | minisat22_linux_rerun | m22 | OPTIMAL | 13.834 → 7.861 |

## Các điểm cần lưu ý

- Đồ thị chưa được bất kỳ cấu hình nào chứng minh tối ưu: GEOM100a, GEOM100b, GEOM110a, GEOM110b, GEOM120a, GEOM120b.
- Có 17 lượt solve vượt mốc 90s hơn 1 giây; timeout native có thể dừng muộn, chi tiết trong JSON chẩn đoán.
- Chỉ có một lần lặp/seed: kết quả mô tả đợt này, chưa đủ để kết luận xếp hạng tổng quát.
- Không đo peak RSS của solver; không dùng tổng RAM máy để kết luận mức sử dụng bộ nhớ.
- Tổng adapter wall của các kết quả được chọn không phải thời gian từ lúc khởi chạy tới lúc hoàn tất; không cộng lại lượt lỗi hoặc thời gian sleep đã thay thế.

## Artifact của cùng đợt full

- [methods.csv](../summary/coursework-c53cff09f2bc-full-methods.csv): 13 dòng dữ liệu.
- [instances.csv](../summary/coursework-c53cff09f2bc-full-instances.csv): 33 dòng dữ liệu.
- [classes.csv](../summary/coursework-c53cff09f2bc-full-classes.csv): 39 dòng dữ liệu.
- [backends.csv](../summary/coursework-c53cff09f2bc-full-backends.csv): 17 dòng dữ liệu.
- [recoveries.csv](../summary/coursework-c53cff09f2bc-full-recoveries.csv): 5 dòng dữ liệu.
- [Log kết quả đã kiểm tra](coursework-c53cff09f2bc-full-verified.log): đủ các lượt được chọn, backend và môi trường thực tế.
- [Chẩn đoán JSON](coursework-c53cff09f2bc-full-diagnostics.json): kết quả kiểm tra, lịch sử khôi phục và các giới hạn diễn giải.

Tạo lại từ repo: `.venv/Scripts/python.exe scripts/build_full_report.py`.
