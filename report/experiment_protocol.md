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

Đợt full dùng **seed 47, 1 lần lặp, 1 worker, 90s tìm kiếm/lượt**. Không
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
.venv/Scripts/python.exe scripts/check_full_results.py
.venv/Scripts/python.exe scripts/build_full_report.py
```

[Full gần nhất](../results/raw/coursework-5a3319bb699b-full.jsonl) có
**268 OPTIMAL, 65 FEASIBLE, 96 TIMEOUT, 0 ERROR** sau khôi phục. Cả 297 lượt
SAT được chọn dùng MiniSat22. Bốn lượt native crash trên Windows đã được
chạy lại bằng cùng PySAT 1.9.dev21 trên Docker Linux. Môi trường mới và
lịch sử lỗi/kết quả bị thay đều được giữ trong JSONL.

Để chạy lại bốn lượt phục hồi:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/rerun_full_minisat22_docker.ps1 -Apply
```

Validator kiểm tra mọi đỉnh, cạnh và objective. Công cụ kiểm tra full còn
đối chiếu ma trận, seed/timeout/worker, checksum và tính nhất quán của
optimum/cận giữa các engine. TIMEOUT/FEASIBLE không chứng minh tối ưu;
lỗi engine/license không chứng minh vô nghiệm.

Chất lượng nghiệm dùng đủ 33 đồ thị. Runtime dùng **29 đồ thị chung cho
mọi cấu hình**, loại bốn đồ thị có lượt đo lại trên Linux. Nhóm backend/OS
có số lượng khác nhau chỉ dùng chẩn đoán. Gap tới nghiệm tốt nhất ghi nhận
chỉ là gap tối ưu nếu optimum của đồ thị đã được chứng minh.

Chỉ một seed/lần lặp nên chưa kết luận xếp hạng tổng quát. Chưa đo peak
RSS; RAM máy không phải bộ nhớ cực đại solver. Tổng adapter time được
chọn không bao gồm lượt bị thay, sleep và thời gian nhàn rỗi. Chi tiết tại
[báo cáo được tạo](../results/diagnostics/coursework-5a3319bb699b-full-report.md).
