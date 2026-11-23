# Tổng hợp các lần chạy full

**4 lần chạy, 1716 lượt hợp lệ.** Mỗi file full giữ riêng một đợt.
Seed theo thứ tự: 47, 74, 47, 36. Các lần cùng seed vẫn là hai đợt đo riêng; không đổi seed hay gộp mất dòng.

| Lần chạy | Seed | Tổng | OPTIMAL | FEASIBLE | TIMEOUT | ERROR |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [coursework-5a3319bb699b](../raw/coursework-5a3319bb699b-full.jsonl) | 47 | 429 | 268 | 65 | 96 | 0 |
| [coursework-7c9e0a9bfe48](../raw/coursework-7c9e0a9bfe48-full.jsonl) | 74 | 429 | 262 | 70 | 97 | 0 |
| [coursework-968c372a5ade](../raw/coursework-968c372a5ade-full.jsonl) | 47 | 429 | 275 | 61 | 93 | 0 |
| [coursework-c53cff09f2bc](../raw/coursework-c53cff09f2bc-full.jsonl) | 36 | 429 | 267 | 66 | 96 | 0 |

## Chất lượng nghiệm và runtime chung

Chất lượng dùng đủ 33 đồ thị của mỗi lần; gap tính theo nghiệm tốt nhất trên từng đồ thị trong tất cả các lần.
Runtime dùng cùng **26 đồ thị × 4 lần × 13 cấu hình = 1352 lượt cùng môi trường**.
Loại khỏi mọi lần và mọi cấu hình các đồ thị có lượt khôi phục khác môi trường/backend: GEOM100a, GEOM110b, GEOM120b, GEOM70a, GEOM80b, GEOM90a, GEOM90b.

| Cấu hình | Tổng | OPTIMAL | FEASIBLE | TIMEOUT | Khớp nghiệm tốt nhất | Gap TB (%) | Lượt runtime | Solve TB (s) | Build TB (s) | Wall TB (s) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| cp-sat | 132 | 99 | 33 | 0 | 109 | 0.461 | 104 | 15.521 | 0.782 | 16.683 |
| cplex-cp | 132 | 73 | 59 | 0 | 102 | 0.562 | 104 | 31.075 | 0.814 | 32.288 |
| cplex-mip | 132 | 39 | 93 | 0 | 40 | 17.455 | 104 | 60.281 | 0.183 | 60.782 |
| gurobi-mip | 132 | 55 | 77 | 0 | 57 | 11.569 | 104 | 47.913 | 0.552 | 48.835 |
| sat-hybrid-incremental | 132 | 105 | 0 | 27 | 114 | 0.192 | 104 | 10.860 | 0.073 | 11.196 |
| sat-hybrid-incremental-binary | 132 | 105 | 0 | 27 | 107 | 1.968 | 104 | 11.086 | 0.073 | 11.400 |
| sat-hybrid-repeated | 132 | 106 | 0 | 26 | 121 | 0.125 | 104 | 10.821 | 1.899 | 12.999 |
| sat-order-incremental | 132 | 106 | 0 | 26 | 115 | 0.194 | 104 | 11.173 | 0.068 | 11.569 |
| sat-order-incremental-binary | 132 | 106 | 0 | 26 | 109 | 1.722 | 104 | 10.966 | 0.041 | 11.256 |
| sat-order-repeated | 132 | 107 | 0 | 25 | 118 | 0.153 | 104 | 10.838 | 1.204 | 12.374 |
| sat-pairwise-incremental | 132 | 57 | 0 | 75 | 73 | 2.129 | 104 | 43.503 | 0.386 | 44.276 |
| sat-pairwise-incremental-binary | 132 | 57 | 0 | 75 | 62 | 13.800 | 104 | 42.310 | 0.242 | 42.851 |
| sat-pairwise-repeated | 132 | 57 | 0 | 75 | 70 | 2.215 | 104 | 42.523 | 11.189 | 54.083 |

Có 3 seed khác nhau trong 4 đợt; không xem các đợt trùng seed là các seed độc lập.
Một số lượt ở đợt đầu chạy trực tiếp, các đợt sau dùng tiến trình riêng. Wall gồm chi phí khởi động worker; xem solve/build riêng và cột `paired_isolated_process_runs` khi so sánh.
TIMEOUT/FEASIBLE vẫn có nghiệm hợp lệ nhưng chưa chứng minh tối ưu. Không cộng thời gian sleep hoặc lần đo bị thay vào runtime.

## File tổng hợp

- [methods.csv](../summary/coursework-comparison-methods.csv): 13 dòng.
- [instances.csv](../summary/coursework-comparison-instances.csv): 33 dòng.
- [classes.csv](../summary/coursework-comparison-classes.csv): 39 dòng.
- [backends.csv](../summary/coursework-comparison-backends.csv): 28 dòng.
- [recoveries.csv](../summary/coursework-comparison-recoveries.csv): 35 dòng.
- [experiments.csv](../summary/coursework-comparison-experiments.csv): 4 dòng.
- [experiment-methods.csv](../summary/coursework-comparison-experiment-methods.csv): 52 dòng.
- [Metadata và checksum](coursework-comparison-diagnostics.json).
- [Biên bản kiểm tra sleep và gộp nguồn](four-experiments-audit.json).
