# Tổng hợp các lần chạy full

**5 lần chạy, 2145 lượt hợp lệ.** Mỗi file full giữ riêng một đợt.
Seed theo thứ tự: 47, 74, 47, 36, 113. Các lần cùng seed vẫn là hai đợt đo riêng; không đổi seed hay gộp mất dòng.

| Lần chạy | Seed | Tổng | OPTIMAL | FEASIBLE | TIMEOUT | ERROR |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [coursework-5a3319bb699b](../raw/coursework-5a3319bb699b-full.jsonl) | 47 | 429 | 268 | 65 | 96 | 0 |
| [coursework-7c9e0a9bfe48](../raw/coursework-7c9e0a9bfe48-full.jsonl) | 74 | 429 | 262 | 70 | 97 | 0 |
| [coursework-968c372a5ade](../raw/coursework-968c372a5ade-full.jsonl) | 47 | 429 | 275 | 61 | 93 | 0 |
| [coursework-c53cff09f2bc](../raw/coursework-c53cff09f2bc-full.jsonl) | 36 | 429 | 267 | 66 | 96 | 0 |
| [coursework-217761d0ad0d](../raw/coursework-217761d0ad0d-full.jsonl) | 113 | 429 | 276 | 59 | 94 | 0 |

## Chất lượng nghiệm và runtime chung

Chất lượng dùng đủ 33 đồ thị của mỗi lần; gap tính theo nghiệm tốt nhất trên từng đồ thị trong tất cả các lần.
Runtime dùng cùng **25 đồ thị × 5 lần × 13 cấu hình = 1625 lượt cùng môi trường**.
Loại khỏi mọi lần và mọi cấu hình các đồ thị có lượt khôi phục khác môi trường/backend: GEOM100a, GEOM110b, GEOM120b, GEOM70a, GEOM70b, GEOM80b, GEOM90a, GEOM90b.

| Cấu hình | Tổng | OPTIMAL | FEASIBLE | TIMEOUT | Khớp nghiệm tốt nhất | Gap TB (%) | Lượt runtime | Solve TB (s) | Build TB (s) | Wall TB (s) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| cp-sat | 165 | 125 | 40 | 0 | 140 | 0.396 | 125 | 14.840 | 0.725 | 15.924 |
| cplex-cp | 165 | 94 | 71 | 0 | 129 | 0.533 | 125 | 28.255 | 0.761 | 29.389 |
| cplex-mip | 165 | 50 | 115 | 0 | 51 | 17.389 | 125 | 58.127 | 0.171 | 58.604 |
| gurobi-mip | 165 | 70 | 95 | 0 | 72 | 11.224 | 125 | 44.886 | 0.493 | 45.727 |
| sat-hybrid-incremental | 165 | 131 | 0 | 34 | 141 | 0.211 | 125 | 11.241 | 0.073 | 11.577 |
| sat-hybrid-incremental-binary | 165 | 132 | 0 | 33 | 134 | 2.055 | 125 | 11.524 | 0.072 | 11.843 |
| sat-hybrid-repeated | 165 | 132 | 0 | 33 | 149 | 0.148 | 125 | 11.216 | 1.936 | 13.430 |
| sat-order-incremental | 165 | 133 | 0 | 32 | 147 | 0.163 | 125 | 11.474 | 0.063 | 11.851 |
| sat-order-incremental-binary | 165 | 132 | 0 | 33 | 135 | 1.868 | 125 | 11.357 | 0.041 | 11.649 |
| sat-order-repeated | 165 | 134 | 0 | 31 | 149 | 0.140 | 125 | 11.162 | 1.087 | 12.566 |
| sat-pairwise-incremental | 165 | 73 | 0 | 92 | 90 | 2.146 | 125 | 40.816 | 0.357 | 41.537 |
| sat-pairwise-incremental-binary | 165 | 71 | 0 | 94 | 78 | 13.670 | 125 | 40.337 | 0.241 | 40.876 |
| sat-pairwise-repeated | 165 | 71 | 0 | 94 | 87 | 2.207 | 125 | 40.510 | 10.036 | 50.895 |

Có 4 seed khác nhau trong 5 đợt; không xem các đợt trùng seed là các seed độc lập.
Một số lượt ở đợt đầu chạy trực tiếp, các đợt sau dùng tiến trình riêng. Wall gồm chi phí khởi động worker; xem solve/build riêng và cột `paired_isolated_process_runs` khi so sánh.
TIMEOUT/FEASIBLE vẫn có nghiệm hợp lệ nhưng chưa chứng minh tối ưu. Không cộng thời gian sleep hoặc lần đo bị thay vào runtime.

## File tổng hợp

- [methods.csv](../summary/coursework-comparison-methods.csv): 13 dòng.
- [instances.csv](../summary/coursework-comparison-instances.csv): 33 dòng.
- [classes.csv](../summary/coursework-comparison-classes.csv): 39 dòng.
- [backends.csv](../summary/coursework-comparison-backends.csv): 28 dòng.
- [recoveries.csv](../summary/coursework-comparison-recoveries.csv): 43 dòng.
- [experiments.csv](../summary/coursework-comparison-experiments.csv): 5 dòng.
- [experiment-methods.csv](../summary/coursework-comparison-experiment-methods.csv): 65 dòng.
- [Metadata và checksum](coursework-comparison-diagnostics.json).
- [Biên bản kiểm tra sleep và gộp nguồn](five-experiments-audit.json).
