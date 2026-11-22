# Quy trình thực nghiệm hiện tại

## Thiết kế

Bộ benchmark gồm **33 GEOM**, không gồm ví dụ nhỏ. Nguồn, checksum và quy
tắc chuyển đổi tại [data/README.md](../data/README.md). Bài toán tối thiểu
hóa màu nguyên dương lớn nhất, với khoảng cách màu trên mỗi cạnh ít nhất
bằng trọng số.

So sánh **13 cấu hình**: pairwise/order/hybrid × repeated descending,
incremental descending, incremental binary; cùng CP Optimizer, CPLEX MIP,
Gurobi MIP và CP-SAT. SAT dùng MiniSat22, không phá đối xứng. MIP dùng
chung đặc tả assignment; mọi engine nhận cùng cận và nghiệm tham lam.

Ba đợt full dùng **seed 47, 74, 47**, mỗi đợt **1 lần lặp, 1 worker,
90s tìm kiếm/lượt**. Mỗi đợt được lưu trong một file full riêng; seed 47
được đo hai lần, không xem đây là ba seed độc lập. Không
timeout build; lưu build, solve và wall riêng. Lặp bổ sung dùng seed +
repeat. Chạy tuần tự trên cùng máy, ghi môi trường và phiên bản engine
thực tế vào từng record.

## Chạy và tiếp tục

```powershell
python scripts/setup_environment.py
.venv/Scripts/python.exe scripts/check_environment.py --probe-licenses
.venv/Scripts/python.exe scripts/verify_dataset.py
.venv/Scripts/python.exe scripts/run_coursework_13.py --dry-run
.venv/Scripts/python.exe scripts/run_coursework_13.py --skip-setup
```

Runner hoàn tất 8 cấu hình gốc trên toàn bộ đồ thị trước, rồi chạy 5 SAT
bổ sung. Một lần lặp có 264 + 165 = **429 lượt**. Ngân sách tìm kiếm danh
nghĩa tối đa 10 giờ 43 phút 30 giây, cộng build và điều phối; các lượt dừng
sớm giảm thời gian thực tế. Kết quả flush từng dòng; solver chạy ở tiến
trình riêng để crash native không làm mất record đã hoàn tất. Không có
giới hạn RAM riêng cho solver.

Nếu ngắt, thay `ID` bằng checkpoint thật:

```powershell
.venv/Scripts/python.exe scripts/resume_coursework_13.py --baseline results/raw/coursework-ID-baseline.jsonl --dry-run
.venv/Scripts/python.exe scripts/resume_coursework_13.py --baseline results/raw/coursework-ID-baseline.jsonl --isolated --continue-on-error
```

Giữ thông số, checksum và nghiệm đã ghi; chỉ chạy lượt thiếu. ERROR vẫn
được lưu và trả exit code lỗi, kể cả khi tiếp tục các lượt khác.

## Kiểm tra và tổng hợp đợt full

```powershell
foreach ($id in @('5a3319bb699b', '7c9e0a9bfe48', '968c372a5ade')) {
    $resultFile = "results/raw/coursework-$id-full.jsonl"
    .venv/Scripts/python.exe scripts/check_full_results.py $resultFile
    .venv/Scripts/python.exe scripts/build_full_report.py --input $resultFile
}
.venv/Scripts/python.exe scripts/build_full_report.py --compare results/raw/coursework-5a3319bb699b-full.jsonl results/raw/coursework-7c9e0a9bfe48-full.jsonl results/raw/coursework-968c372a5ade-full.jsonl
```

[Đợt seed 47](../results/raw/coursework-5a3319bb699b-full.jsonl) có
**268 OPTIMAL, 65 FEASIBLE, 96 TIMEOUT, 0 ERROR** sau khôi phục.
[Đợt seed 74](../results/raw/coursework-7c9e0a9bfe48-full.jsonl) có
**262 OPTIMAL, 70 FEASIBLE, 97 TIMEOUT, 0 ERROR**.
[Đợt thứ ba, seed 47](../results/raw/coursework-968c372a5ade-full.jsonl) có
**275 OPTIMAL, 61 FEASIBLE, 93 TIMEOUT, 0 ERROR**. Cả 891 lượt SAT được chọn
dùng MiniSat22. Bốn, hai và sáu lượt ở ba đợt tương ứng bị native crash
trên Windows đã được chạy lại bằng cùng PySAT 1.9.dev21 trên Docker Linux.
Mười tám lượt bị sleep trong hai bộ cũng đã được đo lại trên Windows.
Môi trường mới và lịch sử lỗi/kết quả bị thay đều được giữ trong JSONL.
Đối chiếu ngày 22/11 không phát hiện kết quả đang chọn trùng thời gian
standby trong nhật ký Windows, không có search time vượt ngưỡng kiểm tra.
Các file giai đoạn và retry đã được dọn sau khi đối chiếu từng trường với
file full hoặc lịch sử của nó. Xem [biên bản](../results/diagnostics/three-experiments-audit.json).

Validator kiểm tra mọi đỉnh, cạnh và objective. Công cụ kiểm tra full còn
đối chiếu ma trận, seed/timeout/worker, checksum và tính nhất quán của
optimum/cận giữa các engine. TIMEOUT/FEASIBLE không chứng minh tối ưu;
lỗi engine/license không chứng minh vô nghiệm.

Chất lượng nghiệm dùng đủ 33 đồ thị của mỗi đợt: **99 kết quả/cấu hình**.
Runtime ba đợt lần lượt dùng **29, 31, 28 đồ thị chung cho mọi cấu hình**,
loại các đồ thị có lượt đo lại trên Linux. So sánh cả ba đợt dùng giao
**28 đồ thị × 3 = 84 kết quả/cấu hình**. Nhóm backend/OS
có số lượng khác nhau chỉ dùng chẩn đoán. Gap tới nghiệm tốt nhất ghi nhận
chỉ là gap tối ưu nếu optimum của đồ thị đã được chứng minh.

Ba đợt đo chỉ dùng hai seed, chưa đủ để kết luận xếp hạng tổng quát. Chưa đo peak
RSS; RAM máy không phải bộ nhớ cực đại solver. Tổng adapter time được
chọn không bao gồm lượt bị thay, sleep và thời gian nhàn rỗi. Chi tiết tại
[báo cáo chung](../results/diagnostics/coursework-comparison-report.md).
