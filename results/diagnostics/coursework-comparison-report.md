# Tổng hợp các lần chạy full

**3 lần chạy, 1287 lượt hợp lệ.** Mỗi file full giữ riêng một đợt.
Seed theo thứ tự: 47, 74, 47. Các lần cùng seed vẫn là hai đợt đo riêng; không đổi seed hay gộp mất dòng.

| Lần chạy | Seed | Tổng | OPTIMAL | FEASIBLE | TIMEOUT | ERROR |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [coursework-5a3319bb699b](../raw/coursework-5a3319bb699b-full.jsonl) | 47 | 429 | 268 | 65 | 96 | 0 |
| [coursework-7c9e0a9bfe48](../raw/coursework-7c9e0a9bfe48-full.jsonl) | 74 | 429 | 262 | 70 | 97 | 0 |
| [coursework-968c372a5ade](../raw/coursework-968c372a5ade-full.jsonl) | 47 | 429 | 275 | 61 | 93 | 0 |

## Chất lượng nghiệm và runtime chung

Chất lượng dùng đủ 33 đồ thị của mỗi lần; gap tính theo nghiệm tốt nhất trên từng đồ thị trong tất cả các lần.
Runtime dùng cùng **28 đồ thị × 3 lần × 13 cấu hình = 1092 lượt cùng môi trường**.
Loại khỏi mọi lần và mọi cấu hình các đồ thị có lượt khôi phục khác môi trường/backend: GEOM100a, GEOM110b, GEOM80b, GEOM90a, GEOM90b.

| Cấu hình | Tổng | OPTIMAL | FEASIBLE | TIMEOUT | Khớp nghiệm tốt nhất | Gap TB (%) | Lượt runtime | Solve TB (s) | Build TB (s) | Wall TB (s) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| cp-sat | 99 | 73 | 26 | 0 | 82 | 0.465 | 84 | 19.076 | 0.584 | 19.964 |
| cplex-cp | 99 | 56 | 43 | 0 | 77 | 0.542 | 84 | 34.713 | 0.618 | 35.654 |
| cplex-mip | 99 | 30 | 69 | 0 | 31 | 17.366 | 84 | 61.735 | 0.195 | 62.183 |
| gurobi-mip | 99 | 41 | 58 | 0 | 42 | 11.328 | 84 | 50.185 | 0.705 | 51.187 |
| sat-hybrid-incremental | 99 | 79 | 0 | 20 | 85 | 0.202 | 84 | 13.344 | 0.084 | 13.702 |
| sat-hybrid-incremental-binary | 99 | 79 | 0 | 20 | 80 | 2.121 | 84 | 13.542 | 0.080 | 13.869 |
| sat-hybrid-repeated | 99 | 80 | 0 | 19 | 89 | 0.153 | 84 | 13.296 | 2.395 | 15.978 |
| sat-order-incremental | 99 | 79 | 0 | 20 | 87 | 0.177 | 84 | 13.697 | 0.080 | 14.047 |
| sat-order-incremental-binary | 99 | 80 | 0 | 19 | 82 | 1.793 | 84 | 13.465 | 0.045 | 13.766 |
| sat-order-repeated | 99 | 80 | 0 | 19 | 91 | 0.123 | 84 | 13.386 | 1.497 | 15.152 |
| sat-pairwise-incremental | 99 | 43 | 0 | 56 | 55 | 2.087 | 84 | 46.059 | 0.490 | 46.887 |
| sat-pairwise-incremental-binary | 99 | 43 | 0 | 56 | 46 | 14.017 | 84 | 45.552 | 0.285 | 46.143 |
| sat-pairwise-repeated | 99 | 42 | 0 | 57 | 52 | 2.221 | 84 | 45.857 | 11.789 | 57.956 |

Có 2 seed khác nhau trong 3 đợt; không xem các đợt trùng seed là các seed độc lập.
Một số lượt ở đợt đầu chạy trực tiếp, các đợt sau dùng tiến trình riêng. Wall gồm chi phí khởi động worker; xem solve/build riêng và cột `paired_isolated_process_runs` khi so sánh.
TIMEOUT/FEASIBLE vẫn có nghiệm hợp lệ nhưng chưa chứng minh tối ưu. Không cộng thời gian sleep hoặc lần đo bị thay vào runtime.

## File tổng hợp

- [methods.csv](../summary/coursework-comparison-methods.csv): 13 dòng.
- [instances.csv](../summary/coursework-comparison-instances.csv): 33 dòng.
- [classes.csv](../summary/coursework-comparison-classes.csv): 39 dòng.
- [backends.csv](../summary/coursework-comparison-backends.csv): 27 dòng.
- [recoveries.csv](../summary/coursework-comparison-recoveries.csv): 30 dòng.
- [experiments.csv](../summary/coursework-comparison-experiments.csv): 3 dòng.
- [experiment-methods.csv](../summary/coursework-comparison-experiment-methods.csv): 39 dòng.
- [Metadata và checksum](coursework-comparison-diagnostics.json).
- [Biên bản kiểm tra sleep và gộp nguồn](three-experiments-audit.json).
