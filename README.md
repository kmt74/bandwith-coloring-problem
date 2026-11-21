# Bandwidth Coloring Problem (BCP)

Bộ benchmark hiện tại gồm **33 GEOM × 13 cấu hình**: 9 SAT và 4 CP/MIP.
BCP gán màu nguyên dương sao cho mỗi cạnh `(u,v,w)` thỏa
`abs(c[u] - c[v]) >= w`, đồng thời tối thiểu hóa màu lớn nhất.

## Ma trận 13 cấu hình

| Encoding SAT | Repeated descending | Incremental descending | Incremental binary |
| --- | --- | --- | --- |
| Pairwise | `sat-pairwise-repeated` | `sat-pairwise-incremental` | `sat-pairwise-incremental-binary` |
| Order | `sat-order-repeated` | `sat-order-incremental` | `sat-order-incremental-binary` |
| Hybrid | `sat-hybrid-repeated` | `sat-hybrid-incremental` | `sat-hybrid-incremental-binary` |

Bốn baseline: **CP Optimizer** (`cplex-cp`), **CPLEX MIP** (`cplex-mip`),
**Gurobi MIP** (`gurobi-mip`), **OR-Tools CP-SAT** (`cp-sat`). Registry,
`--methods all` và API benchmark mặc định chỉ chọn đúng 13 cấu hình này.
Encoding phụ còn trong mã nguồn để tham khảo/kiểm thử, không nằm trong
registry chạy benchmark.

SAT dùng MiniSat22, không phá đối xứng. Descending thử `objective-1`,
binary thử giữa cận dưới và incumbent. Repeated dựng lại solver ở mỗi mức;
incremental tái sử dụng solver với assumptions. Mọi nghiệm được kiểm tra
độc lập. Xem [mô hình](report/model_details.md),
[quy trình](report/experiment_protocol.md) và [phân công](TEAM.md).

## Cài đặt

Python >=3.11 và `uv`; CPLEX Studio và license Gurobi cho các engine thương
mại. Từ thư mục gốc repo:

```powershell
python scripts/setup_environment.py
.venv/Scripts/python.exe scripts/check_environment.py --probe-licenses
.venv/Scripts/python.exe -m pytest -q
```

Setup dùng `uv.lock`, tìm CPLEX Studio đã cài và nâng runtime bằng công cụ
IBM. Có thể chỉ rõ `--studio PATH`. CPLEX Community giới hạn kích thước mô
hình; công cụ kiểm tra license có probe 1100 biến. CP Optimizer được tìm
trong Python, PATH, thư mục IBM hoặc biến `CPO_EXECUTABLE`.

Nếu chỉ cài engine miễn phí:

```powershell
uv sync --frozen --extra dev --extra cp-sat --extra sat --python 3.11
```

## Chạy cả bộ

Lệnh chính, dùng môi trường đã cài:

```powershell
.venv/Scripts/python.exe scripts/run_coursework_13.py --skip-setup
```

Mặc định: `--data all --repeats 1 --time-limit 90 --seed 47`, **1 worker**,
chạy tuần tự, mỗi solver ở tiến trình riêng. **Timeout chỉ áp cho tìm
kiếm; build không giới hạn**. Wall time còn gồm build, khởi động worker và
dừng solver, có thể vượt 90s. Không có giới hạn RAM riêng cho solver.

Script hoàn tất **8 cấu hình BTL gốc** trên cả bộ trước: pairwise/order ×
repeated/incremental descending, cộng 4 CP/MIP. Sau đó chạy **5 SAT bổ sung**.
Tổng **33 × 13 = 429 lượt**; ngân sách tìm kiếm tối đa danh nghĩa
**10 giờ 43 phút 30 giây**, cộng build/điều phối. Các lượt kết thúc sớm giảm
thời gian thực tế.

Xem kế hoạch, chưa setup/chạy/tạo kết quả:

```powershell
.venv/Scripts/python.exe scripts/run_coursework_13.py --dry-run
```

Đặt thông số hoặc chỉ chạy phần gốc:

```powershell
.venv/Scripts/python.exe scripts/run_coursework_13.py --skip-setup --time-limit 90 --seed 47 --repeats 1 --output results/raw/my-run.jsonl
.venv/Scripts/python.exe scripts/run_coursework_13.py --skip-setup --baseline-only
```

`--output .../my-run.jsonl` tạo `my-run-baseline.jsonl` và
`my-run-extended.jsonl`, cùng CSV method/instance trong `results/summary/`.
Không ghi đè file có sẵn. Mỗi lượt được flush vào JSONL và in trạng thái,
objective, thời gian ra terminal. TIMEOUT/FEASIBLE vẫn là kết quả hợp lệ;
ERROR giữ chẩn đoán và dừng trước giai đoạn mở rộng.

Chạy riêng một đồ thị hoặc vài cấu hình:

```powershell
.venv/Scripts/python.exe scripts/run_benchmark.py --list-methods
.venv/Scripts/python.exe scripts/run_benchmark.py --data data/benchmark/GEOM20b.json --methods sat-order-incremental cp-sat --isolated --time-limit 90 --output results/raw/selected.jsonl
```

`--data all` tự tìm JSON trong mọi thư mục `data/benchmark*`, bỏ manifest
và ví dụ; bộ đang commit chỉ có 33 GEOM. `--data data/examples` dùng 6 ví
dụ nhỏ. Nguồn dữ liệu tại [data/README.md](data/README.md).

## Tiếp tục lượt bị ngắt

Thay `ID` bằng checkpoint của đợt cần tiếp tục:

```powershell
.venv/Scripts/python.exe scripts/check_coursework_progress.py --baseline results/raw/coursework-ID-baseline.jsonl
.venv/Scripts/python.exe scripts/resume_coursework_13.py --baseline results/raw/coursework-ID-baseline.jsonl --dry-run
.venv/Scripts/python.exe scripts/resume_coursework_13.py --baseline results/raw/coursework-ID-baseline.jsonl --isolated --continue-on-error
```

Resume giữ seed, timeout, checksum và nghiệm đã ghi; chỉ chạy lượt thiếu,
baseline trước rồi mở rộng. `--continue-on-error` tiếp tục các lượt khác
nhưng vẫn ghi ERROR và trả exit code lỗi. Không chạy hai producer cùng
checkpoint. Dòng JSONL cuối dở phải được sửa trước khi resume.

## Kết quả full gần nhất

[coursework-5a3319bb699b-full.jsonl](results/raw/coursework-5a3319bb699b-full.jsonl)
đủ **429 lượt**: **268 OPTIMAL, 65 FEASIBLE, 96 TIMEOUT, 0 ERROR** sau khôi
phục. Toàn bộ **297 lượt SAT được chọn đều dùng MiniSat22**. Bốn lượt đã
chạy lại trên Docker Linux do native crash trên Windows; metadata và lịch
sử được giữ trong file. Runtime chung dùng 29 đồ thị Windows; chất lượng
nghiệm dùng đủ 33.

- [Log đã kiểm tra](results/diagnostics/coursework-5a3319bb699b-full-verified.log).
- [Báo cáo summary/diagnostics](results/diagnostics/coursework-5a3319bb699b-full-report.md).
- [Chi tiết và lịch sử khôi phục](results/README.md).

Kiểm tra hoặc tạo lại summary/log:

```powershell
.venv/Scripts/python.exe scripts/check_full_results.py
.venv/Scripts/python.exe scripts/build_full_report.py
```

Chạy lại đúng bốn lượt bằng MiniSat22 Linux, kiểm tra rồi cập nhật full:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/rerun_full_minisat22_docker.ps1 -Apply
```

Cần Docker Desktop ở chế độ Linux containers. Thay `-Apply` bằng `-DryRun`
để xem kế hoạch. Bỏ `-Apply` thì xuất ứng viên riêng trong diagnostics.
Crash không được thay vào full; kết quả cũ vẫn nằm trong lịch sử.

## Công cụ còn giữ

| Công cụ | Mục đích |
| --- | --- |
| `run_coursework_13.py` | Lệnh chính chạy 9 SAT + 4 CP/MIP |
| `run_benchmark.py` | Chọn một phần trong cùng 13 cấu hình |
| `setup_environment.py`, `check_environment.py` | Cài môi trường, kiểm tra engine/license |
| `check_coursework_progress.py`, `resume_coursework_13.py` | Xem tiến độ và chạy tiếp bộ 13 |
| `check_full_results.py`, `build_full_report.py` | Kiểm tra full, xuất CSV/diagnostics/log |
| `rerun_full_minisat22.py`, `rerun_full_minisat22_docker.ps1` | Phục hồi bằng MiniSat22 Linux |
| `summarize_results.py` | Tổng hợp JSONL mới theo method/instance/class |
| `verify_dataset.py`, `convert_geom_to_json.py` | Kiểm tra manifest/nguồn GEOM, chuyển `.col` |

```powershell
.venv/Scripts/python.exe scripts/verify_dataset.py
.venv/Scripts/python.exe scripts/summarize_results.py --input results/raw/my-run-baseline.jsonl --output results/summary/my-run-methods.csv
```

JSONL lưu coloring, objective/bound, build/solve/wall, kích thước mô hình,
SAT configuration, môi trường và lỗi. OPTIMAL cần chứng minh; FEASIBLE
hoặc TIMEOUT chỉ khẳng định nghiệm khả thi đã kiểm tra. Hợp đồng kết quả
nằm trong `src/bcp_bench/solvers/result_types.py`.
