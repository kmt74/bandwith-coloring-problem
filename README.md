# Bandwidth Coloring Problem

Bộ công cụ thực nghiệm cho bài toán tô màu băng thông (Bandwidth Coloring Problem, BCP), được xây dựng cho Bài tập lớn 2. Dự án so sánh **9 cấu hình SAT và 4 cấu hình CP/MIP** trên **33 đồ thị COLOR02 GEOM**, kèm mã mô hình, dữ liệu, kết quả đã kiểm tra và báo cáo LaTeX.

BCP gán màu nguyên dương `c[v]` cho mỗi đỉnh sao cho `abs(c[u] - c[v]) >= w(u,v)` trên mọi cạnh, đồng thời **tối thiểu hóa nhãn màu lớn nhất**.

[Báo cáo PDF Ver 6](report/paper/main.pdf) · [Mã nguồn báo cáo](report/paper/main.tex) · [Kết quả thực nghiệm](results/README.md) · [Nguồn dữ liệu](data/README.md) · [Quy trình thực nghiệm](report/experiment_protocol.md)

## Phạm vi và kết quả

| Thành phần | Nội dung |
| --- | --- |
| Dữ liệu | 33 đồ thị thuộc các họ GEOM, GEOMa, GEOMb; 20–120 đỉnh |
| Phương pháp | Pairwise, Order, Hybrid × ba chế độ SAT; 4 đối chứng CP/MIP |
| Thiết kế | 5 đợt; seed 47, 74, 47, 36, 113; 1 luồng; 90 giây giải/lượt |
| Kết quả cuối | 2.145 lượt: 1.348 OPTIMAL, 321 FEASIBLE, 476 TIMEOUT, 0 ERROR |
| Đánh giá nghiệm | 33 đồ thị × 5 đợt = 165 lượt/cấu hình |
| So sánh thời gian | Đủ 33 đồ thị × 5 đợt = 165 lượt/cấu hình, gộp Windows/Linux |
| Tổng thời gian | 81.219,10 giây, khoảng 22 giờ 33 phút, cộng Wall của các lượt cuối |

Order Repeated chứng minh tối ưu ở **134/165 lượt**, Order Incremental ở **133/165 lượt**. Trong bốn đối chứng, CP-SAT đạt nhiều lượt tối ưu nhất với **125/165 lượt**. Ít nhất một cấu hình chứng minh tối ưu trên **27/33 đồ thị**. Báo cáo phân tích riêng chất lượng nghiệm, khoảng cận và chi phí dựng/giải để làm rõ các đánh đổi giữa cấu hình.

Các con số mô tả bộ dữ liệu và thiết lập đã đo. Tổng thời gian không gồm những lượt cũ đã được thay thế khi khôi phục. Báo cáo hiện tại dùng đủ 33 đồ thị cho cả thời gian và chất lượng, gộp 24 lượt khôi phục Linux theo giả định ảnh hưởng môi trường không đáng kể. Các tổng hợp lịch sử trong `results/summary` và `results/diagnostics` vẫn lưu cách lọc 25 đồ thị trước đây; bảng và hình hiện tại được tái tạo bằng `report/paper/analysis/`. [Chỉ mục kết quả](results/README.md) và báo cáo giải thích đầy đủ giới hạn và lịch sử khôi phục.

## Các cấu hình

| Mã hóa | Repeated descending | Incremental descending | Incremental binary |
| --- | --- | --- | --- |
| Pairwise | `sat-pairwise-repeated` (P-RD) | `sat-pairwise-incremental` (P-ID) | `sat-pairwise-incremental-binary` (P-IB) |
| Order | `sat-order-repeated` (O-RD) | `sat-order-incremental` (O-ID) | `sat-order-incremental-binary` (O-IB) |
| Hybrid | `sat-hybrid-repeated` (H-RD) | `sat-hybrid-incremental` (H-ID) | `sat-hybrid-incremental-binary` (H-IB) |

| Đối chứng | Định danh CLI | Mã trong báo cáo |
| --- | --- | --- |
| IBM CP Optimizer | `cplex-cp` | CP |
| IBM CPLEX MIP | `cplex-mip` | CM |
| Gurobi MIP | `gurobi-mip` | GM |
| OR-Tools CP-SAT | `cp-sat` | CS |

SAT dùng **MiniSat22** qua PySAT và không phá đối xứng. Repeated dựng lại công thức và bộ giải ở từng ngưỡng; Incremental giữ bộ giải và đổi giả thiết tạm thời. Descending thử ngưỡng ngay dưới nghiệm tốt nhất, còn Binary chọn điểm giữa khoảng cận. CPLEX và Gurobi giải cùng mô hình MIP chọn màu. Mọi nghiệm đều được kiểm tra độc lập trên đồ thị gốc. Xem [chi tiết mô hình](report/model_details.md).

## Cài đặt

Cần **Python 3.11 trở lên**, [uv](https://docs.astral.sh/uv/) và Git. Chạy các lệnh từ gốc repo. `uv run --no-sync` dùng môi trường đã cài mà không tự thay đổi thành phần của môi trường.

```powershell
git clone https://github.com/kmt74/bandwith-coloring-problem.git
cd bandwith-coloring-problem
# Bật UTF-8 khi đường dẫn Windows chứa dấu tiếng Việt.
$env:PYTHONUTF8 = "1"
uv sync --frozen --no-editable --extra dev --extra sat --extra cp-sat --python 3.11
uv run --no-sync python scripts/check_environment.py
uv run --no-sync python -m pytest -q
```

Trên Linux/macOS dùng `export PYTHONUTF8=1` thay dòng PowerShell. `--no-editable` tránh lỗi mã hóa đường dẫn tiếng Việt của setuptools trên Windows. Bộ cài trên đủ cho SAT, CP-SAT và kiểm thử không yêu cầu engine thương mại; các kiểm thử engine thiếu thư viện hoặc license được bỏ qua có ghi lý do.

Để chạy đủ 13 cấu hình, cần IBM CPLEX Optimization Studio với CP Optimizer và license Gurobi phù hợp:

```powershell
uv run --no-sync python scripts/setup_environment.py
uv run --no-sync python scripts/check_environment.py --probe-licenses
```

`setup_environment.py` cài các nhóm phụ thuộc theo `uv.lock`, tìm CPLEX Studio và kết nối runtime IBM đã cài. Có thể truyền `--studio PATH`; `CPO_EXECUTABLE` cho phép chỉ rõ CP Optimizer. Cài thành công gói Python thương mại chưa bảo đảm license đáp ứng các đồ thị lớn, vì vậy cần kiểm tra `--probe-licenses` trước khi đo chính thức.

## Chạy thực nghiệm

### Kiểm tra nhanh

```powershell
uv run --no-sync python scripts/run_benchmark.py --list-methods
uv run --no-sync python scripts/verify_dataset.py
uv run --no-sync python scripts/run_coursework_13.py --dry-run
```

Chạy SAT và CP-SAT trên sáu đồ thị nhỏ có nghiệm tối ưu đã biết:

```powershell
uv run --no-sync python scripts/run_benchmark.py --data data/examples --methods sat-order-incremental cp-sat --isolated --time-limit 3 --output results/raw/local-smoke.jsonl
```

Đây là đầu vào kiểm thử, tách biệt với 33 đồ thị benchmark. Chọn tên đầu ra mới mỗi lần chạy; runner từ chối ghi đè tệp có sẵn.

### Chạy toàn bộ 33 đồ thị

Sau khi đã cài và kiểm tra đủ engine:

```powershell
uv run --no-sync python scripts/run_coursework_13.py --skip-setup --time-limit 90 --seed 47 --repeats 1 --output results/raw/new-experiment.jsonl
```

Runner hoàn tất tám cấu hình gốc trước, sau đó chạy năm cấu hình SAT mở rộng, tạo `new-experiment-baseline.jsonl`, `new-experiment-extended.jsonl` và CSV tổng hợp. Mỗi cấu hình chạy tuần tự trong tiến trình riêng. Một đợt có **429 lượt**; ngân sách giải tối đa danh nghĩa là **10 giờ 43 phút 30 giây**, chưa cộng dựng mô hình và điều phối. Thời gian thực tế giảm khi các lượt kết thúc sớm.

**Giới hạn 90 giây chỉ áp dụng cho pha giải.** Repeated cộng thời gian mọi lời gọi SAT trong lượt. Build không có giới hạn riêng; Wall còn gồm khởi động tiến trình và dọn tài nguyên. Runner ngăn tự ngủ khi chạy; không gập máy hoặc cho máy ngủ thủ công lúc đo thời gian.

Chọn đồ thị/phương pháp bằng `scripts/run_benchmark.py --help`. Tiếp tục checkpoint và phục hồi lỗi được hướng dẫn trong [quy trình thực nghiệm](report/experiment_protocol.md).

## Khảo sát bổ sung: 3600 giây tìm kiếm

Đợt ngày **27–28/12/2026** chạy ba cấu hình Order và CP-SAT trên sáu đồ thị
GEOM100a/b, GEOM110a/b, GEOM120a/b; seed 47, một luồng, **3600 giây tìm kiếm/lượt**,
không giới hạn build. Sau khôi phục hai native crash bằng cùng MiniSat22/PySAT
trên Linux, kết quả đủ **24 lượt: 16 OPTIMAL, 4 FEASIBLE, 4 TIMEOUT, 0 ERROR**.
Năm đồ thị đã có chứng minh tối ưu; GEOM120b còn trong **[72, 83]**.

[Kết quả, lịch sử khôi phục và hướng dẫn chạy](results/timeout-3600s-order-cpsat/README.md)
được lưu riêng với năm đợt 90 giây và chưa tích hợp vào báo cáo PDF Ver 6.
`scripts/rerun_timeouts.py` chọn các map luôn hết giờ trong năm đợt cũ;
`scripts/retry_timeout_errors.py` chỉ khôi phục ERROR sau khi đợt đã hoàn tất.

## Kiểm tra và tái phân tích dữ liệu đã công bố

`results/raw/` lưu năm tệp `coursework-*-full.jsonl`, mỗi tệp có đúng 429 lượt. Bản ghi chứa nghiệm, cận, seed, mã băm đồ thị, Build/Solve/Wall, cấu hình SAT, môi trường thực thi và lịch sử khôi phục.

Kiểm tra một đợt mà không chạy lại solver:

```powershell
uv run --no-sync python scripts/check_full_results.py results/raw/coursework-5a3319bb699b-full.jsonl
```

Kiểm tra cả năm đợt, tạo lại bảng tổng hợp và báo cáo đối chiếu:

```powershell
$fullFiles = @('5a3319bb699b', '7c9e0a9bfe48', '968c372a5ade', 'c53cff09f2bc', '217761d0ad0d') | ForEach-Object { "results/raw/coursework-$_-full.jsonl" }
foreach ($resultFile in $fullFiles) {
    uv run --no-sync python scripts/check_full_results.py $resultFile
    uv run --no-sync python scripts/build_full_report.py --input $resultFile
}
uv run --no-sync python scripts/build_full_report.py --compare $fullFiles --audit results/diagnostics/five-experiments-audit.json
```

Giữ riêng hai đợt seed 47. `OPTIMAL` yêu cầu cận khớp nghiệm; `FEASIBLE` và `TIMEOUT` có thể có nghiệm hợp lệ nhưng chưa chứng minh tối ưu. Khớp nghiệm tham chiếu nội bộ cũng chưa đủ để kết luận tối ưu.

## Tái tạo báo cáo

[Bản PDF hoàn chỉnh](report/paper/main.pdf) có sẵn để đọc. Mã phân tích dùng trực tiếp dữ liệu và mô hình ở thư mục gốc, kiểm tra SHA-256 theo biên bản năm đợt rồi sinh bảng/hình; không thực hiện lại 2.145 lượt benchmark.

```powershell
uv sync --frozen --no-editable --extra sat --extra report --python 3.11
uv run --no-sync python report/paper/analysis/analyze.py
uv run --no-sync python report/paper/analysis/interpretation.py
uv run --no-sync python report/paper/analysis/runtime_summary.py
uv run --no-sync python report/paper/analysis/figures.py
```

Biên dịch bằng [Tectonic](https://tectonic-typesetting.github.io/):

```powershell
Push-Location report/paper
tectonic main.tex
Pop-Location
```

Cũng có thể dùng XeLaTeX hoặc Overleaf. Thiết lập font, các tệp cần tải lên và hướng dẫn chi tiết nằm trong [README của báo cáo](report/paper/README.md). Nếu cần chạy kiểm thử sau khi chỉ cài nhóm báo cáo, thêm `--extra dev --extra cp-sat` vào lệnh `uv sync`.

## Cấu trúc repository

```text
data/                  33 đồ thị GEOM, manifest và sáu đầu vào kiểm thử
src/bcp_bench/         Mô hình, mã hóa SAT, bộ điều phối và kiểm tra nghiệm
scripts/               CLI cài đặt, chạy, phục hồi và kiểm tra kết quả
tests/                 Kiểm thử mô hình, bộ giải, dữ liệu và quy trình
results/raw/           Năm tệp kết quả gốc sau khôi phục
results/summary/       CSV dẫn xuất theo cấu hình, đồ thị và đợt đo
results/diagnostics/   Biên bản, checksum và lịch sử kiểm tra/khôi phục
report/paper/          Báo cáo cuối, bảng, hình vector và mã tái phân tích
docker/minisat22/      Môi trường Linux phục hồi các lượt SAT lỗi native
```

Đồ thị nhỏ và mã Sequential AMO được giữ để kiểm thử/đối chiếu; Sequential không thuộc ma trận 13 cấu hình. Môi trường Python, cache và tệp biên dịch tạm được bỏ qua bởi Git. Dữ liệu đo gốc và bằng chứng khôi phục được giữ để truy nguyên.

## Nhóm thực hiện

| Thành viên | Mã sinh viên | Email |
| --- | --- | --- |
| Khúc Minh Tiến | 24021639 | 24021639@vnu.edu.vn |
| Đoàn Trọng Nghĩa | 24021583 | 24021583@vnu.edu.vn |
| Nguyễn Ngọc Thắng | 24021623 | 24021623@vnu.edu.vn |

Khoa Công nghệ Thông tin, Trường Đại học Công nghệ, Đại học Quốc gia Hà Nội. Phân công được ghi trong [TEAM.md](TEAM.md).

## Nguồn và giấy phép

Dữ liệu GEOM được chuyển đổi từ [COLOR02](https://mat.tepper.cmu.edu/COLOR02/INSTANCES/); nguồn, phép chuyển đổi và checksum nằm trong [manifest](data/benchmark/manifest.json). Nguồn COLOR02 không nêu giấy phép rõ ràng. Repository hiện chưa công bố giấy phép mã nguồn; CPLEX, CP Optimizer và Gurobi tuân theo điều khoản riêng của nhà cung cấp. Tài liệu học thuật nằm trong [refs.bib](report/paper/refs.bib).
