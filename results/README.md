# Ba lần chạy hoàn chỉnh

Kiểm tra ngày **22/11/2026**. Mỗi lần chạy giữ trong một file full riêng, đủ **33 GEOM × 13 cấu hình = 429 lượt**.
Ba đợt đo có seed **47, 74, 47**: hai seed khác nhau, không phải ba seed độc lập.

| Lần | File full | Seed | OPTIMAL | FEASIBLE | TIMEOUT | ERROR | Khôi phục |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | [coursework-5a3319bb699b-full.jsonl](raw/coursework-5a3319bb699b-full.jsonl) | 47 | 268 | 65 | 96 | 0 | 5 |
| 2 | [coursework-7c9e0a9bfe48-full.jsonl](raw/coursework-7c9e0a9bfe48-full.jsonl) | 74 | 262 | 70 | 97 | 0 | 19 |
| 3 | [coursework-968c372a5ade-full.jsonl](raw/coursework-968c372a5ade-full.jsonl) | 47 | 275 | 61 | 93 | 0 | 6 |
| Tổng | | | 805 | 196 | 286 | 0 | 30 |

Đợt thứ ba hoàn tất lúc **18:00 ngày 22/11/2026 (UTC+7)**. Tổng **1.287 lượt**, mọi lượt có nghiệm hợp lệ.
Cả **891 lượt SAT dùng MiniSat22 (`m22`), cùng PySAT 1.9.dev21**. Bốn baseline vẫn là CP Optimizer, CPLEX MIP, Gurobi MIP và CP-SAT.
Cả ba đợt dùng 1 worker, 90 giây tìm kiếm/lượt, không timeout dựng mô hình.

## Báo cáo tổng hợp ba lần

- [Báo cáo chung](diagnostics/coursework-comparison-report.md): kết quả từng đợt, chất lượng và runtime theo 13 cấu hình.
- [CSV theo cấu hình](summary/coursework-comparison-methods.csv): 99 kết quả chất lượng/cấu hình; 84 kết quả runtime chung/cấu hình.
- [CSV từng đợt](summary/coursework-comparison-experiments.csv): 3 dòng, giữ seed thực tế.
- [CSV từng cấu hình trong từng đợt](summary/coursework-comparison-experiment-methods.csv): 39 dòng.
- [CSV theo đồ thị](summary/coursework-comparison-instances.csv), [nhóm GEOM](summary/coursework-comparison-classes.csv), [backend/OS](summary/coursework-comparison-backends.csv), [khôi phục](summary/coursework-comparison-recoveries.csv).
- [Metadata và checksum nguồn](diagnostics/coursework-comparison-diagnostics.json).

Chất lượng nghiệm dùng đủ 33 đồ thị × 3 lần. Gap chuẩn hóa theo nghiệm tốt nhất trên từng đồ thị trong cả ba đợt; không xếp hạng bằng trung bình objective thô.
Runtime dùng cùng **28 đồ thị Windows × 3 lần × 13 cấu hình = 1.092 lượt**. Loại cùng GEOM100a, GEOM110b, GEOM80b, GEOM90a, GEOM90b khỏi mọi cấu hình và mọi đợt vì có ít nhất một lượt được khôi phục trên Linux.
Các báo cáo riêng lần lượt dùng 29, 31 và 28 đồ thị. Khi so sánh ba đợt, dùng báo cáo chung, không gộp trực tiếp trung bình của ba tập khác nhau.

## Kiểm tra và lịch sử khôi phục

[Biên bản kiểm tra ba đợt](diagnostics/three-experiments-audit.json) lưu SHA-256, trạng thái, các khoảng standby đã kiểm tra và đối chiếu từng nguồn trước khi dọn.
[Biên bản hai đợt trước](diagnostics/two-experiments-audit.json) được giữ làm bằng chứng của lần dọn trước.

- Mỗi đợt đủ ma trận, không thiếu, thừa hoặc trùng. Mọi coloring được kiểm tra độc lập; checksum, seed, ngân sách, worker và cấu hình SAT hợp lệ.
- Optimum/cận nhất quán giữa các engine và cả ba đợt. Không còn ERROR, không có số đo đang chọn trùng sự kiện sleep/Modern Standby trong nhật ký Windows còn lưu, không có search time vượt ngưỡng 90 + 30 giây.
- Lần 1 khôi phục 5 lượt: 4 native crash đo lại trên Linux, 1 lượt sleep đo lại trên Windows.
- Lần 2 khôi phục 19 lượt: 2 native crash đo lại trên Linux, 17 lượt sleep đo lại trên Windows.
- Lần 3 khôi phục 6 lượt native crash bằng MiniSat22 Linux: GEOM110b/order repeated, GEOM110b/order incremental, GEOM90b/order repeated, GEOM100a/hybrid incremental, GEOM80b/hybrid incremental binary và GEOM90a/hybrid incremental binary.
- Tổng 12 lượt crash và 18 lượt sleep đã có lần đo thay thế hợp lệ. Không còn lượt cần chạy lại. TIMEOUT có nghiệm hợp lệ vẫn là kết quả đầy đủ, chưa chứng minh tối ưu.

Kết quả bị thay, thời gian cũ, trace native và các lần từng dùng MiniSatGH được giữ trong `recovery_history`. Không sửa/cắt thời gian hay đổi nhãn backend của lịch sử. Các lượt Linux được ghi đúng môi trường thực tế trong metadata.
`experiment_id` liên kết một đợt hoàn chỉnh; `run_id` giữ ID thật của process. Hai đợt cùng seed 47 vẫn là hai lần đo độc lập về file và ID, không đổi seed để tạo ba seed giả.
File baseline/extended, snapshot và retry chỉ được chuyển vào Windows Recycle Bin sau khi đối chiếu mọi trường với full hoặc lịch sử. Mỗi đợt hoàn tất chỉ giữ một JSONL. Full giữ nguyên checksum trong quá trình tổng hợp/dọn.

## Báo cáo riêng từng lần

| Artifact | Lần 1, seed 47 | Lần 2, seed 74 | Lần 3, seed 47 |
| --- | --- | --- | --- |
| Báo cáo | [Xem](diagnostics/coursework-5a3319bb699b-full-report.md) | [Xem](diagnostics/coursework-7c9e0a9bfe48-full-report.md) | [Xem](diagnostics/coursework-968c372a5ade-full-report.md) |
| Log đã kiểm tra | [Xem](diagnostics/coursework-5a3319bb699b-full-verified.log) | [Xem](diagnostics/coursework-7c9e0a9bfe48-full-verified.log) | [Xem](diagnostics/coursework-968c372a5ade-full-verified.log) |
| Theo cấu hình | [Xem](summary/coursework-5a3319bb699b-full-methods.csv) | [Xem](summary/coursework-7c9e0a9bfe48-full-methods.csv) | [Xem](summary/coursework-968c372a5ade-full-methods.csv) |
| Theo đồ thị | [Xem](summary/coursework-5a3319bb699b-full-instances.csv) | [Xem](summary/coursework-7c9e0a9bfe48-full-instances.csv) | [Xem](summary/coursework-968c372a5ade-full-instances.csv) |
| Theo nhóm GEOM | [Xem](summary/coursework-5a3319bb699b-full-classes.csv) | [Xem](summary/coursework-7c9e0a9bfe48-full-classes.csv) | [Xem](summary/coursework-968c372a5ade-full-classes.csv) |
| Theo backend/OS | [Xem](summary/coursework-5a3319bb699b-full-backends.csv) | [Xem](summary/coursework-7c9e0a9bfe48-full-backends.csv) | [Xem](summary/coursework-968c372a5ade-full-backends.csv) |
| Khôi phục | [Xem](summary/coursework-5a3319bb699b-full-recoveries.csv) | [Xem](summary/coursework-7c9e0a9bfe48-full-recoveries.csv) | [Xem](summary/coursework-968c372a5ade-full-recoveries.csv) |
| Chẩn đoán JSON | [Xem](diagnostics/coursework-5a3319bb699b-full-diagnostics.json) | [Xem](diagnostics/coursework-7c9e0a9bfe48-full-diagnostics.json) | [Xem](diagnostics/coursework-968c372a5ade-full-diagnostics.json) |

Verified log là bản xuất 429 kết quả từ JSONL và có SHA-256 nguồn; không phải transcript terminal. CSV/báo cáo là dữ liệu dẫn xuất của ba lần chạy, không phải các đợt bổ sung.

## Tạo lại báo cáo

Từ thư mục gốc repo:

```powershell
$fullFiles = @('5a3319bb699b', '7c9e0a9bfe48', '968c372a5ade') | ForEach-Object { "results/raw/coursework-$_-full.jsonl" }
foreach ($resultFile in $fullFiles) {
    .venv/Scripts/python.exe scripts/check_full_results.py $resultFile
    .venv/Scripts/python.exe scripts/build_full_report.py --input $resultFile
}
.venv/Scripts/python.exe scripts/build_full_report.py --compare $fullFiles
```

Checker kiểm tra nghiệm, ma trận và thông số. `--compare` đối chiếu các đợt rồi xuất bảng chung, giữ mọi lần đo kể cả trùng seed; từ chối đếm lại bản sao cùng file. Biên bản kiểm tra ngày 22/11 có thêm đối chiếu sự kiện standby và nguồn trước khi dọn.

Không resume từ checkpoint của ba đợt đã hoàn tất sau khi đã dọn. Với đợt mới, giữ checkpoint đến lúc `resume_coursework_13.py --repair --finalize` xác nhận full; chỉ dọn sau khi chứng minh mọi dòng đã được giữ trong full hoặc lịch sử.

Chưa đo peak RSS. Ba đợt chỉ có hai seed; số liệu tổng hợp mang tính mô tả, chưa đủ để suy ra thứ hạng tổng quát hoặc khoảng tin cậy.
