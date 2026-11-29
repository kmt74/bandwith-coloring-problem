# Quy trình thực nghiệm hiện tại

Báo cáo hoàn chỉnh và cách tái tạo bảng/hình tại [report/paper](paper/README.md).

## Thiết kế

Bộ benchmark gồm **33 GEOM**, không gồm ví dụ nhỏ. Nguồn, checksum và quy
tắc chuyển đổi tại [data/README.md](../data/README.md). Bài toán tối thiểu
hóa màu nguyên dương lớn nhất, với khoảng cách màu trên mỗi cạnh ít nhất
bằng trọng số.

So sánh **13 cấu hình**: pairwise/order/hybrid × repeated descending,
incremental descending, incremental binary; cùng CP Optimizer, CPLEX MIP,
Gurobi MIP và CP-SAT. SAT dùng MiniSat22, không phá đối xứng. MIP dùng
chung đặc tả assignment; mọi engine nhận cùng cận và nghiệm tham lam.

Năm đợt full dùng **seed 47, 74, 47, 36, 113**, mỗi đợt **1 lần lặp, 1 worker,
90s tìm kiếm/lượt**. Mỗi đợt được lưu trong một file full riêng; seed 47
được đo hai lần, năm đợt dùng bốn seed khác nhau. Không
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

Năm file full giữ riêng từng đợt; số liệu và liên kết tại
[chỉ mục kết quả](../results/README.md). Tổng **2.145 lượt hợp lệ**:
**1.348 OPTIMAL, 321 FEASIBLE, 476 TIMEOUT, 0 ERROR** sau khôi phục.
Cả 1.485 lượt SAT dùng MiniSat22 cùng PySAT 1.9.dev21.

```powershell
$fullFiles = @('5a3319bb699b', '7c9e0a9bfe48', '968c372a5ade', 'c53cff09f2bc', '217761d0ad0d') | ForEach-Object { "results/raw/coursework-$_-full.jsonl" }
foreach ($resultFile in $fullFiles) {
    .venv/Scripts/python.exe scripts/check_full_results.py $resultFile
    .venv/Scripts/python.exe scripts/build_full_report.py --input $resultFile
}
.venv/Scripts/python.exe scripts/build_full_report.py --compare $fullFiles --audit results/diagnostics/five-experiments-audit.json
```

Mọi coloring, checksum và cấu hình được kiểm tra độc lập; optimum/cận
nhất quán giữa các engine và cả năm đợt. Không còn lỗi hoặc số đo đang
chọn trùng các sự kiện standby trong nhật ký Windows được kiểm tra.
[Biên bản](../results/diagnostics/five-experiments-audit.json) lưu checksum,
đối chiếu mọi dòng nguồn và bằng chứng kiểm tra. Sau khi đối chiếu, file thành phần
đã chuyển ra thư mục lưu trữ ngoài repo; `results/raw` chỉ còn đúng năm full
chứa đủ 2.145 kết quả và lịch sử khôi phục.

Tổng 24 lượt native crash đã được đo lại bằng MiniSat22 Linux, giữ cùng
PySAT 1.9.dev21. Mười chín lượt nhiễm sleep được đo lại trên Windows.
Kết quả cũ và trace được giữ trong `recovery_history`; không cắt thời gian
hoặc đổi nhãn lỗi cũ. TIMEOUT/FEASIBLE vẫn có nghiệm hợp lệ nhưng chưa
chứng minh tối ưu; lỗi engine/license không chứng minh vô nghiệm.

Chất lượng và thời gian trong báo cáo hiện tại đều dùng đủ **33 đồ thị × 5 đợt = 165 kết quả/cấu hình**. Các lượt Windows và 24 lượt khôi phục Linux được gộp theo giả định ảnh hưởng môi trường không đáng kể; giữ nguyên mọi số đo, không quy đổi. GM tốc độ chỉ dùng các cặp cùng đồ thị/đợt mà cả hai cấu hình đạt OPT. Giả định chưa được kiểm tra bằng phép đo đối ứng giữa hai môi trường.

Các CSV và báo cáo lịch sử trong `results/summary/` và `results/diagnostics/` giữ nguyên cách lọc 25 đồ thị Windows. Tái tạo phân tích đầy đủ hiện tại bằng `report/paper/analysis/analyze.py`, `interpretation.py` và `figures.py` theo [hướng dẫn báo cáo](paper/README.md).

Năm đợt chỉ có bốn seed (47 xuất hiện hai lần). Thống kê mô tả các đợt này,
chưa đủ để kết luận thứ hạng tổng quát hoặc khoảng tin cậy. Chưa đo peak
RSS; tổng RAM máy không phải peak RAM solver. Tổng adapter time không
bao gồm các lượt bị thay, sleep, idle và toàn bộ điều phối. Chi tiết tại
[báo cáo chung](../results/diagnostics/coursework-comparison-report.md).

Tổng Wall của 2.145 bản ghi cuối là **81.219,10 giây** (khoảng 22 giờ 33 phút), không gồm những lượt đã bị thay thế khi đo lại. Tái tính bằng `python report/paper/analysis/runtime_summary.py`.
