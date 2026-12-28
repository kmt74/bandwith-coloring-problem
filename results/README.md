# Năm lần chạy hoàn chỉnh

**Phạm vi báo cáo hiện tại:** [bản báo cáo và mã phân tích](../report/paper/README.md) dùng đủ 33 đồ thị và 165 lượt mỗi cấu hình cho cả thời gian, gộp các lượt Windows/Linux theo giả định ảnh hưởng môi trường không đáng kể. Các CSV, chẩn đoán và phép lọc 25 đồ thị được mô tả bên dưới là bản tổng hợp lịch sử, được giữ nguyên để truy nguyên dữ liệu.

Kiểm tra ngày **24/11/2026**. Mỗi lần giữ trong một file full riêng, đủ **33 GEOM × 13 cấu hình = 429 lượt**.
Năm đợt đo có seed **47, 74, 47, 36, 113** (bốn seed khác nhau); seed thực tế và ID từng đợt được giữ nguyên.

| Lần | File full | Seed | OPTIMAL | FEASIBLE | TIMEOUT | ERROR | Khôi phục |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | [coursework-5a3319bb699b-full.jsonl](raw/coursework-5a3319bb699b-full.jsonl) | 47 | 268 | 65 | 96 | 0 | 5 |
| 2 | [coursework-7c9e0a9bfe48-full.jsonl](raw/coursework-7c9e0a9bfe48-full.jsonl) | 74 | 262 | 70 | 97 | 0 | 19 |
| 3 | [coursework-968c372a5ade-full.jsonl](raw/coursework-968c372a5ade-full.jsonl) | 47 | 275 | 61 | 93 | 0 | 6 |
| 4 | [coursework-c53cff09f2bc-full.jsonl](raw/coursework-c53cff09f2bc-full.jsonl) | 36 | 267 | 66 | 96 | 0 | 5 |
| 5 | [coursework-217761d0ad0d-full.jsonl](raw/coursework-217761d0ad0d-full.jsonl) | 113 | 276 | 59 | 94 | 0 | 8 |
| Tổng | | | 1348 | 321 | 476 | 0 | 43 |

Bộ seed 113 hoàn tất lúc **12:42 ngày 24/11/2026 (UTC+7)**. Tổng **2.145 lượt**, mỗi lượt có nghiệm hợp lệ.
Cả **1.485 lượt SAT dùng MiniSat22 (`m22`), cùng PySAT 1.9.dev21**. Bốn baseline là CP Optimizer, CPLEX MIP, Gurobi MIP và CP-SAT.
Thông số chung: **1 worker, 90 giây tìm kiếm/lượt**, không timeout dựng mô hình.

## Khảo sát bổ sung 3600 giây, ngày 27–28/12/2026

[Thư mục khảo sát và hướng dẫn](timeout-3600s-order-cpsat/README.md) lưu riêng
24 lượt trên 6 map × 3 cấu hình Order/CP-SAT, seed 47, một luồng, giới hạn
**3600 giây tìm kiếm**, không giới hạn build. Kết quả cuối sau khôi phục:
**16 OPTIMAL, 4 FEASIBLE, 4 TIMEOUT, 0 ERROR**. GEOM110b đã được chứng minh
optimum 77; chỉ GEOM120b chưa có chứng minh tối ưu, cận tổng hợp [72,83].

Giữ checkpoint gốc có hai native crash, hai lần thử mới trên Linux và bản
[kết quả sau khôi phục](timeout-3600s-order-cpsat/error-retries/recovered-candidate.jsonl).
Các lần khôi phục được cấp mới 3600 giây tìm kiếm/lượt vì thời gian search trước
crash không được ghi lại; không coi giá trị 0 trong dòng lỗi là số đo thực tế.
Bộ này chưa được gộp vào các tổng hợp 90 giây hoặc PDF Ver 6 bên dưới.

## Báo cáo tổng hợp năm lần

- [Báo cáo chung](diagnostics/coursework-comparison-report.md): kết quả mỗi lần, chất lượng nghiệm và runtime theo 13 cấu hình.
- [CSV theo cấu hình](summary/coursework-comparison-methods.csv): **165 kết quả chất lượng/cấu hình**, **125 kết quả runtime chung/cấu hình**.
- [CSV từng đợt](summary/coursework-comparison-experiments.csv): 5 dòng.
- [CSV từng cấu hình trong từng đợt](summary/coursework-comparison-experiment-methods.csv): 65 dòng.
- [Theo đồ thị](summary/coursework-comparison-instances.csv), [nhóm GEOM](summary/coursework-comparison-classes.csv), [backend/OS](summary/coursework-comparison-backends.csv), [khôi phục](summary/coursework-comparison-recoveries.csv).
- [Metadata và checksum nguồn](diagnostics/coursework-comparison-diagnostics.json).

Chất lượng nghiệm dùng đủ 33 đồ thị × 5 lần. Gap được chuẩn hóa theo nghiệm tốt nhất trên từng đồ thị trong cả năm đợt; chỉ là gap tối ưu nếu đã có chứng minh tối ưu.
Runtime dùng cùng **25 đồ thị Windows × 5 lần × 13 cấu hình = 1625 lượt**. Loại cùng GEOM100a, GEOM110b, GEOM120b, GEOM70a, GEOM70b, GEOM80b, GEOM90a, GEOM90b khỏi mọi cấu hình và mọi đợt vì có ít nhất một lượt khôi phục khác môi trường.
Các báo cáo riêng lần lượt dùng 29, 31, 28, 29 và 27 đồ thị. So sánh cả năm đợt phải dùng bảng chung với cùng 25 đồ thị.
Một số lượt ở đợt đầu chạy trực tiếp, các đợt sau dùng tiến trình riêng. Wall có chi phí khởi động worker; xem solve/build riêng và cột `paired_isolated_process_runs`.

## Kiểm tra và lịch sử khôi phục

[Biên bản kiểm tra năm đợt](diagnostics/five-experiments-audit.json) lưu SHA-256, trạng thái, các khoảng standby đã kiểm tra và đối chiếu từng nguồn với full hoặc lịch sử.
[Biên bản hai đợt](diagnostics/two-experiments-audit.json), [ba đợt](diagnostics/three-experiments-audit.json) và [bốn đợt](diagnostics/four-experiments-audit.json) giữ bằng chứng các lần tổng hợp trước.

- Không thiếu, thừa hoặc trùng lượt. Mọi coloring được kiểm tra độc lập; checksum, seed, ngân sách, worker và cấu hình SAT hợp lệ.
- Optimum/cận nhất quán giữa các engine và cả năm đợt. Không còn ERROR, số đo đang chọn trùng sự kiện sleep/Modern Standby trong nhật ký Windows còn lưu, hoặc search time vượt ngưỡng 90 + 30 giây.
- Lần 1 khôi phục 5 lượt: 4 native crash trên Linux, 1 lượt sleep trên Windows.
- Lần 2 khôi phục 19 lượt: 2 native crash trên Linux, 17 lượt sleep trên Windows.
- Lần 3 khôi phục 6 lượt native crash trên Linux.
- Lần 4 khôi phục 5 lượt: 4 native crash bằng MiniSat22 Linux và GEOM80a/pairwise incremental bị hơn 9 giờ standby được đo lại trên Windows.
- Lần 5 khôi phục 8 lượt native crash bằng MiniSat22 Linux; đủ trace lỗi trong `recovery_history`.
- Tổng **24 lượt crash và 19 lượt sleep** đã có kết quả thay thế hợp lệ. Không còn lượt cần chạy lại; lần kiểm tra này không mở solver mới vì dữ liệu hiện tại đã hợp lệ. TIMEOUT/FEASIBLE có nghiệm nhưng chưa chứng minh tối ưu.

Kết quả bị thay, thời gian cũ, trace native và các lần từng dùng MiniSatGH được giữ trong `recovery_history`. Không sửa/cắt thời gian hoặc đổi backend của lịch sử. Các lượt Linux có metadata môi trường thực tế.
`experiment_id` liên kết một đợt hoàn chỉnh; `run_id` giữ ID thật của process. Hai đợt seed 47 vẫn là hai đợt đo riêng.
`results/raw` hiện chỉ có đúng **5 file JSONL full** của năm đợt 90 giây. Mỗi full chứa đủ 429 lượt của một đợt; checksum của cả năm full giữ nguyên sau khi dọn. Các JSONL của khảo sát 3600 giây được lưu riêng trong `results/timeout-3600s-order-cpsat/`.

Baseline/extended, snapshot và retry của bốn đợt trước đã chuyển vào Windows Recycle Bin sau khi đối chiếu mọi trường với full hoặc lịch sử. Đợt thứ năm đã đối chiếu đủ 12 file nguồn cùng file thử rỗng; tổng 28 file dư gồm checkpoint, retry, log rời, CSV thành phần, lock và placeholder đã chuyển ra thư mục lưu trữ ngoài repo. Dữ liệu và trace lỗi vẫn có đầy đủ trong full/recovery history; chi tiết và checksum trong biên bản kiểm tra.

File `coursework-34cd7fee8c32-baseline.jsonl` của lần thử 3.600 giây đã dừng, rỗng, đã được chuyển ra ngoài repo và không tính vào năm đợt 90 giây.

## Báo cáo riêng từng lần

| Artifact | Lần 1, seed 47 | Lần 2, seed 74 | Lần 3, seed 47 | Lần 4, seed 36 | Lần 5, seed 113 |
| --- | --- | --- | --- | --- | --- |
| Báo cáo | [Xem](diagnostics/coursework-5a3319bb699b-full-report.md) | [Xem](diagnostics/coursework-7c9e0a9bfe48-full-report.md) | [Xem](diagnostics/coursework-968c372a5ade-full-report.md) | [Xem](diagnostics/coursework-c53cff09f2bc-full-report.md) | [Xem](diagnostics/coursework-217761d0ad0d-full-report.md) |
| Log đã kiểm tra | [Xem](diagnostics/coursework-5a3319bb699b-full-verified.log) | [Xem](diagnostics/coursework-7c9e0a9bfe48-full-verified.log) | [Xem](diagnostics/coursework-968c372a5ade-full-verified.log) | [Xem](diagnostics/coursework-c53cff09f2bc-full-verified.log) | [Xem](diagnostics/coursework-217761d0ad0d-full-verified.log) |
| Theo cấu hình | [Xem](summary/coursework-5a3319bb699b-full-methods.csv) | [Xem](summary/coursework-7c9e0a9bfe48-full-methods.csv) | [Xem](summary/coursework-968c372a5ade-full-methods.csv) | [Xem](summary/coursework-c53cff09f2bc-full-methods.csv) | [Xem](summary/coursework-217761d0ad0d-full-methods.csv) |
| Theo đồ thị | [Xem](summary/coursework-5a3319bb699b-full-instances.csv) | [Xem](summary/coursework-7c9e0a9bfe48-full-instances.csv) | [Xem](summary/coursework-968c372a5ade-full-instances.csv) | [Xem](summary/coursework-c53cff09f2bc-full-instances.csv) | [Xem](summary/coursework-217761d0ad0d-full-instances.csv) |
| Theo nhóm GEOM | [Xem](summary/coursework-5a3319bb699b-full-classes.csv) | [Xem](summary/coursework-7c9e0a9bfe48-full-classes.csv) | [Xem](summary/coursework-968c372a5ade-full-classes.csv) | [Xem](summary/coursework-c53cff09f2bc-full-classes.csv) | [Xem](summary/coursework-217761d0ad0d-full-classes.csv) |
| Theo backend/OS | [Xem](summary/coursework-5a3319bb699b-full-backends.csv) | [Xem](summary/coursework-7c9e0a9bfe48-full-backends.csv) | [Xem](summary/coursework-968c372a5ade-full-backends.csv) | [Xem](summary/coursework-c53cff09f2bc-full-backends.csv) | [Xem](summary/coursework-217761d0ad0d-full-backends.csv) |
| Khôi phục | [Xem](summary/coursework-5a3319bb699b-full-recoveries.csv) | [Xem](summary/coursework-7c9e0a9bfe48-full-recoveries.csv) | [Xem](summary/coursework-968c372a5ade-full-recoveries.csv) | [Xem](summary/coursework-c53cff09f2bc-full-recoveries.csv) | [Xem](summary/coursework-217761d0ad0d-full-recoveries.csv) |
| Chẩn đoán JSON | [Xem](diagnostics/coursework-5a3319bb699b-full-diagnostics.json) | [Xem](diagnostics/coursework-7c9e0a9bfe48-full-diagnostics.json) | [Xem](diagnostics/coursework-968c372a5ade-full-diagnostics.json) | [Xem](diagnostics/coursework-c53cff09f2bc-full-diagnostics.json) | [Xem](diagnostics/coursework-217761d0ad0d-full-diagnostics.json) |

Verified log là bản xuất 429 kết quả từ JSONL và có SHA-256 nguồn; không phải transcript terminal. CSV/báo cáo là dữ liệu dẫn xuất, không phải các đợt chạy bổ sung.

## Tạo lại báo cáo

Từ thư mục gốc repo:

```powershell
$fullFiles = @('5a3319bb699b', '7c9e0a9bfe48', '968c372a5ade', 'c53cff09f2bc', '217761d0ad0d') | ForEach-Object { "results/raw/coursework-$_-full.jsonl" }
foreach ($resultFile in $fullFiles) {
    .venv/Scripts/python.exe scripts/check_full_results.py $resultFile
    .venv/Scripts/python.exe scripts/build_full_report.py --input $resultFile
}
.venv/Scripts/python.exe scripts/build_full_report.py --compare $fullFiles --audit results/diagnostics/five-experiments-audit.json
```

Checker kiểm tra nghiệm, ma trận và thông số. `--compare` đối chiếu các đợt và giữ các đợt trùng seed; từ chối đếm lại bản sao cùng file. `--audit` liên kết biên bản kiểm tra sleep/gộp nguồn đúng bộ dữ liệu.

Không resume từ các checkpoint đã dọn. Đợt mới cần giữ checkpoint đến lúc `resume_coursework_13.py --repair --finalize` xác nhận full; chỉ dọn sau khi chứng minh mọi dòng đã được giữ trong full hoặc lịch sử.

Chưa đo peak RSS. Năm đợt chỉ dùng bốn seed; thống kê mang tính mô tả, chưa đủ để suy ra thứ hạng tổng quát hoặc khoảng tin cậy.
