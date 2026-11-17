# Bandwidth Coloring Problem (BCP)

So sánh SAT, CP và MIP cho bài toán gán màu nguyên dương sao cho mọi cạnh
`(u, v, w)` thỏa `abs(c[u] - c[v]) >= w`. Mục tiêu là tối thiểu hóa màu lớn
nhất, không phải số màu phân biệt. Đồ thị rỗng có mục tiêu 0; đồ thị có đỉnh
nhưng không có cạnh có mục tiêu 1.

## Trạng thái triển khai

Phân công chi tiết nằm trong [TEAM.md](TEAM.md).

- Nền tảng của Tiến: parser JSON bất biến, validator độc lập, cận màu, hợp đồng
  kết quả, benchmark tuần tự, CLI và kiểm tra môi trường đã có triển khai.
- Đủ 16 cấu hình SAT: pairwise/sequential/order/hybrid × repeated/incremental
  × descending/binary; cùng backend MiniSat22, chưa dùng phá đối xứng.
  Test đối chiếu vét cạn, assumptions tăng/giảm, tái sử dụng solver và timeout.
- Đủ 4 cấu hình CP/MIP: CP Optimizer, CPLEX MIP, Gurobi MIP và CP-SAT.
  Hai engine MIP dùng chung đặc tả toán học, miền màu và cách dựng ràng buộc.
- Ma trận mới đã qua 233 test và 160 lượt smoke: 120 lượt trên 6 ví dụ,
  20 lượt GEOM20b cùng optimum 13, 20 lượt GEOM120b đều có nghiệm hợp lệ;
  0 ERROR. Chưa có thực nghiệm dài đủ 52 instance hiện tại × 20 cấu hình.
- Có công cụ tổng hợp JSONL thành CSV theo method, instance hoặc họ instance.
- Có 52 instance benchmark: 33 GEOM, 5 MS-CAP thực tế và 14 Erdős–Rényi
  ngẫu nhiên, cùng 6 ví dụ nhỏ để kiểm tra đúng/sai. Xem [data/README.md](data/README.md).
- Bộ 8 cấu hình ban đầu đã chạy đúng trên bộ ví dụ và GEOM20b. Runtime của máy hiện
  tại đã được nối với CPLEX Studio 22.2, vượt qua kiểm tra 1100 biến. Máy mới
  chỉ cài từ PyPI có thể vẫn bị giới hạn của Community Edition.
- Kiểm tra GEOM của bộ 8 cấu hình ban đầu: 33 instance x 8 = 264 lượt,
  không có ERROR, mọi lượt đều có nghiệm hợp lệ. Ngân sách tìm kiếm 1 giây,
  một lần lặp: 93 OPTIMAL, 97 FEASIBLE và 74 TIMEOUT giữ incumbent.
- Báo cáo khoa học theo mẫu và thực nghiệm dài để công bố vẫn cần hoàn thiện.

## Cài đặt trên Windows

Python >=3.11 và `uv`. Dùng môi trường riêng của dự án:

```powershell
python scripts/setup_environment.py
.venv/Scripts/python.exe -m pytest -q
.venv/Scripts/python.exe scripts/check_environment.py --probe-licenses --output results/raw/environment.json
```

`uv.lock` khóa các phiên bản dependency. Có thể chỉ cài các engine miễn phí:

```powershell
uv sync --frozen --extra dev --extra cp-sat --extra sat --python 3.11
```

`setup_environment.py` cài dependency từ lock, tìm Studio đã cài qua biến
`CPLEX_STUDIO_DIRxxx` hoặc thư mục IBM tiêu chuẩn và nâng runtime bằng công
cụ chính thức của IBM. Có thể chọn bằng `--studio PATH`; script không tải
Studio hoặc tự cấp license. Exit code khác 0 cho biết cần sửa môi trường
trước khi chạy đủ các engine.

Các extra là `dev`, `cp-sat`, `sat`, `commercial`. `commercial` cài package
IBM/Gurobi, nhưng không tự cấp license đầy đủ. Công cụ kiểm tra giải một mô
hình nhỏ bằng từng engine, phân biệt thiếu package, lỗi engine, timeout và
lỗi license. CPLEX còn được kiểm tra bằng mô hình 1100 biến để phát hiện
Community Edition, hiển thị `AVAILABLE_LIMITED` và exit code 1 nếu bị giới hạn.
Thành công trên mô hình nhỏ chưa đảm bảo license hỗ trợ mô hình benchmark lớn.
CP Optimizer được tìm trong môi trường Python, PATH, thư mục
IBM tiêu chuẩn, hoặc biến `CPO_EXECUTABLE`.

Nếu đã cài CPLEX Optimization Studio bản đầy đủ hợp lệ, IBM cung cấp lệnh
nâng runtime của môi trường Python từ Community Edition:

```powershell
& .venv/Scripts/docplex.exe config --upgrade "DUONG_DAN_CPLEX_OPTIMIZATION_STUDIO_DA_CAI"
.venv/Scripts/python.exe scripts/check_environment.py --probe-licenses
```

Thay đường dẫn ví dụ bằng thư mục cài đặt thực tế. Xem
[hướng dẫn runtime của IBM](https://www.ibm.com/docs/en/icos/22.1.2?topic=rnco2-cplex-python-api-now-installed-using-pip-conda).
Lệnh không tự tải hoặc cấp license Studio. Sau khi nâng runtime, tránh cài
lại package `cplex` từ PyPI nếu không muốn quay lại runtime Community.

## Đầu vào và giao diện chung

```json
{
  "id": "example-3-vertices",
  "vertices": 3,
  "edges": [[0, 1, 2], [1, 2, 1]],
  "source": "handwritten-example"
}
```

`load_graph(path)` trả về `WeightedGraph(id, num_vertices, edges, source,
metadata)`. Chỉ số đỉnh là `0..n-1`; cạnh và màu dùng số nguyên thật sự, không
nhận boolean, chuỗi hay số thực. Parser chuẩn hóa `u < v`, gộp cạnh trùng
cùng trọng số, từ chối trọng số mâu thuẫn, self-loop, chỉ số sai, trọng số
không dương và khóa JSON trùng. Nguồn và các trường phụ được giữ lại, đóng
băng đệ quy và xuất được bằng `to_dict()`.

`validate_coloring(graph, coloring, objective=None)` nhận mapping đỉnh sang
màu hoặc dãy màu theo thứ tự đỉnh. Hàm kiểm tra mọi đỉnh/cạnh và trả màu lớn
nhất; nghiệm sai hoặc objective sai gây `ValueError`.

`compute_bounds(graph)` trả `ColorBounds(lower_bound, upper_bound, coloring)`.
Cận trên lấy từ first-fit theo bậc có trọng số giảm dần, thứ tự hòa theo ID.
Cận dưới là `max(w+1)` trên các cạnh: hai màu cách nhau ít nhất `w`, với màu
nhỏ nhất >=1, buộc màu lớn nhất >=`w+1`. Đồ thị không cạnh dùng cận 0 hoặc 1
theo số đỉnh. Nghiệm tham lam luôn được validator kiểm tra.

Mọi adapter trả `bcp_bench.solvers.result_types.SolverResult`:

| Trạng thái | Ý nghĩa |
| --- | --- |
| `OPTIMAL` | Có nghiệm hợp lệ và chứng minh tối ưu; bound bằng objective |
| `FEASIBLE` | Có nghiệm hợp lệ, chưa chứng minh tối ưu |
| `INFEASIBLE` | Không có nghiệm trong miền đã mô hình hóa, có chứng minh |
| `TIMEOUT` | Hết thời gian; có thể giữ incumbent nhưng không tuyên bố tối ưu |
| `ERROR` | Lỗi triển khai, môi trường, engine, license hoặc nghiệm sai |

Kết quả chứa coloring, objective, best bound, thời gian dựng/giải/tổng,
số biến/ràng buộc/clause và thông báo lỗi. Benchmark kiểm tra lại hợp đồng
và nghiệm trước khi ghi. BCP không giới hạn miền luôn có nghiệm tham lam,
vì vậy báo `INFEASIBLE` trong benchmark bị coi là kết quả sai.

## Các cấu hình và giao diện adapter

**20 cấu hình = 16 SAT + 4 CP/MIP.** Kế hoạch và ma trận đầy đủ nằm trong
[report/sat_expansion_plan.md](report/sat_expansion_plan.md).

| Encoding SAT | Repeated giảm dần | Incremental giảm dần | Repeated binary | Incremental binary |
| --- | --- | --- | --- | --- |
| pairwise | `sat-pairwise-repeated` | `sat-pairwise-incremental` | `sat-pairwise-repeated-binary` | `sat-pairwise-incremental-binary` |
| sequential | `sat-sequential-repeated` | `sat-sequential-incremental` | `sat-sequential-repeated-binary` | `sat-sequential-incremental-binary` |
| order | `sat-order-repeated` | `sat-order-incremental` | `sat-order-repeated-binary` | `sat-order-incremental-binary` |
| hybrid | `sat-hybrid-repeated` | `sat-hybrid-incremental` | `sat-hybrid-repeated-binary` | `sat-hybrid-incremental-binary` |

Mọi method SAT dùng `sat_repeated.solve_bcp_sat_repeated` hoặc
`sat_incremental.solve_bcp_sat_incremental` theo cột repeated/incremental.
Tên không có hậu tố `-binary` luôn là descending, giữ nguyên ý nghĩa của
bốn tên baseline cũ.

| Method | Module | Hàm được benchmark gọi |
| --- | --- | --- |
| `cplex-cp` | `cplex_cp` | `solve_bcp_cplex_cp` |
| `cplex-mip` | `cplex_mip` | `solve_bcp_cplex_mip` |
| `gurobi-mip` | `gurobi_mip` | `solve_bcp_gurobi` |
| `cp-sat` | `ortools_cp_sat` | `solve_bcp_ortools` |

Các module nằm trong `bcp_bench.solvers`. Giao diện nhận `graph` và keyword
`time_limit_s`, `num_workers`, `random_seed`, `upper_bound`; SAT nhận thêm
`encoding` và `search_strategy` (`descending` mặc định hoặc `binary`).
Lỗi engine hoặc license vẫn có record `ERROR`, không bị bỏ qua.

Pairwise dùng đúng pairwise at-most-one và cấm các cặp màu quá gần nhau.
Sequential giữ nguyên biến assignment, ALO và clause cạnh, thay riêng AMO
bằng bộ đếm tuần tự Sinz: K-1 biến phụ và 3K-4 clause/đỉnh khi K >= 2.
Order hiện dùng `y[v,i] = (c(v) <= i)`, với ngưỡng 0 là false và ngưỡng K
là true; incremental ép `y[v,k]`. Quy ước này được ghi trong mã và test.
Hybrid thêm cả x và y, liên kết `x[v,i] <=> (y[v,i] and not y[v,i-1])`;
clause cạnh dùng x cho màu chính xác và y cho khoảng, tối đa ba literal.
Repeated dựng solver mới ở mỗi mức; incremental giữ một solver và thay
assumptions. Cả hai dùng MiniSat22 vì backend này hỗ trợ ngắt an toàn bằng
`solve_limited(expect_interrupt=True)`. Seed điều khiển các cực tính ban đầu.
Descending thử `objective-1`. Binary thử `floor((LB+objective-1)/2)`;
SAT cập nhật incumbent, UNSAT cập nhật `LB=k+1` rồi tiếp tục. Chỉ kết luận
tối ưu khi incumbent bằng cận dưới đã chứng minh. Binary có thể tăng mức
thử sau UNSAT; assumptions cũ không được thêm thành clause vĩnh viễn.
Timeout giữ incumbent đã kiểm tra và không được đổi thành chứng nhận tối ưu.

CP-SAT dùng biến màu nguyên và hai bất đẳng thức có điều kiện cho mỗi cạnh.
Hai adapter MIP dùng cùng mô hình assignment: biến nhị phân `x[v,i]`, biến
nguyên `K`, `sum_i x[v,i]=1`, `K >= sum_i i*x[v,i]`. Mỗi cạnh `(u,v,w)` và
màu `i` có bất đẳng thức `x[u,i] + sum_{j: abs(i-j)<w} x[v,j] <= 1`.
Với exactly-one của v, đây là cách gộp chính xác các cặp màu xung đột thành
một hàng; không thay đổi tập nghiệm nguyên. Cả hai engine nhận cùng nghiệm
tham lam làm MIP start và đặt optimality gap bằng 0. CP Optimizer và CP-SAT
cũng nhận nghiệm tham lam làm starting point/hint.

## Chạy benchmark

Một lệnh chuẩn bị môi trường, chạy đủ 20 cấu hình và xuất hai CSV tổng hợp:

```powershell
python scripts/run_all.py --data data/benchmark/GEOM20b.json --time-limit 5
```

Kiểm tra danh sách, parser, ID duy nhất và số lượt trước khi chạy. `--dry-run`
không setup môi trường, không gọi solver và không tạo file kết quả:

```powershell
python scripts/run_all.py --dry-run --time-limit 60 --repeats 3
```

Chạy cả 52 instance hiện tại với 3 lần lặp và ngân sách tìm kiếm 60 giây/lượt:

```powershell
python scripts/run_all.py --data all --time-limit 60 --repeats 3 --seed 42
```

`--data all` là mặc định của cả `run_all.py` và `run_benchmark.py`: tự tìm
mọi JSON trong các thư mục `data/benchmark*`, kể cả thư mục con, bỏ qua
`manifest.json`. Hiện tại gồm `benchmark`, `benchmark_real`, `benchmark_random`;
các bộ benchmark mới theo cùng quy ước tên sẽ được nhận tự động. Sáu ví dụ
trong `data/examples` chỉ chạy khi chọn rõ thư mục đó.

Runner tạo một JSONL chung cho tất cả các bộ đã chọn và in đường dẫn CSV theo
method/instance. Dùng `--skip-setup` nếu môi trường đã được cấu hình, và
`--output results/raw/TEN_MOI.jsonl` để đặt tên. Khi không dùng `--skip-setup`,
lệnh setup và kiểm tra môi trường trước khi chạy benchmark. Dựng mô hình không nằm trong ngân sách
tìm kiếm, nên tổng thời gian thực tế có thể dài hơn nhiều, đặc biệt với SAT
pairwise repeated. Ngân sách 60 giây x 3 lần lặp cho cả bộ có thể chạy lâu.

| Tham số | Mặc định | Ý nghĩa |
| --- | --- | --- |
| `--data` | `all` | Toàn bộ benchmark, hoặc đường dẫn một JSON/thư mục |
| `--time-limit` | `60` | Giây tìm kiếm mỗi method/instance/repeat, chưa gồm dựng mô hình |
| `--repeats` | `1` | Số lần lặp |
| `--seed` | `42` | Seed ban đầu; lần lặp `r` dùng `seed+r` |
| `--dry-run` | Tắt | Kiểm tra dữ liệu, in danh sách và kế hoạch rồi thoát |
| `--output` | Tự sinh ở `run_all.py` | Tên JSONL mới; bắt buộc ở `run_benchmark.py` khi chạy thật |
| `--skip-setup` | Tắt | Chỉ có ở `run_all.py`; dùng lại `.venv` đã cấu hình |

`run_all.py` chạy đủ 20 method, cố định 1 worker, xuất JSONL và hai CSV.
`run_benchmark.py` cho chọn `--methods` và `--workers` (mặc định 1), xuất JSONL;
dùng `summarize_results.py` nếu cần CSV sau đó.

CLI chi tiết cho một hoặc nhiều cấu hình:

```powershell
.venv/Scripts/python.exe scripts/run_benchmark.py --data data/examples --methods cp-sat --time-limit 5 --output results/raw/examples.jsonl
.venv/Scripts/python.exe scripts/run_benchmark.py --data all --methods cp-sat --repeats 3 --time-limit 60 --seed 42 --workers 1 --output results/raw/cp-sat-all.jsonl
```

Để chạy riêng từng bộ, dùng `--data data/benchmark`, `--data data/benchmark_real`
hoặc `--data data/benchmark_random`. Đường dẫn thư mục được đọc đệ quy;
`--data data` sẽ chọn cả ví dụ nhỏ, nên dùng `--data all` cho bộ benchmark.
`--methods all` (mặc định) yêu cầu đủ 20 cấu hình, hoặc truyền danh sách method cách nhau
bằng dấu cách. CLI trả exit code 1 nếu có bất kỳ record ERROR, 2 nếu sai
tham số/đầu vào. File kết quả có sẵn được bảo vệ; dùng `--append` để thêm lượt
chạy mới, được phân biệt bằng `run_id`.

Liệt kê method và chạy riêng hai biến thể mới:

```powershell
.venv/Scripts/python.exe scripts/run_benchmark.py --list-methods
.venv/Scripts/python.exe scripts/run_benchmark.py --data data/benchmark/GEOM20b.json --methods sat-sequential-incremental-binary sat-hybrid-incremental-binary --time-limit 60 --output results/raw/new-sat-methods.jsonl
```

Với 52 instance, 20 cấu hình, 3 lần lặp và 60 giây, có 3.120 lượt và
52 giờ ngân sách tìm kiếm nếu mọi lượt dùng hết giờ; cộng riêng chi phí dựng.
Đây là cấu hình khởi đầu có thể tái lập; nhóm cần chốt ngân sách thực nghiệm
trước khi lấy số liệu chính thức.

Chạy tuần tự theo đường dẫn instance, repeat rồi method. Repeat thứ `r` dùng
seed `seed+r` giống nhau cho mọi method. Cận màu và dữ liệu đầu vào giống
nhau giữa các engine; mặc định 1 worker. `time_limit_s` là ngân sách tìm
kiếm của solver, không bao gồm import/dựng mô hình; `wall_time_s` đo toàn bộ
lời gọi adapter. Lưu riêng build/solve time, không suy ra solve time từ wall.
Với SAT, giới hạn là tổng ngân sách tìm kiếm qua mọi mức, không cấp lại toàn
bộ thời gian cho mỗi mức. `num_sat_calls` đếm các lần gọi SAT thực tế;
`sat_configuration` ghi encoding, search strategy, incremental, backend và
trạng thái phá đối xứng. CSV thêm `mean_num_sat_calls_nonerror`; file cũ
không có trường này vẫn đọc được và để trống giá trị tương ứng.

Mỗi dòng JSONL chứa ID/checksum instance, nguồn, cấu hình, seed, repeat,
limit/worker, cận ban đầu, trạng thái, objective/bound, nghiệm, kết quả kiểm
tra nghiệm, kích thước mô hình, thời gian và môi trường (Python, engine,
CPU, RAM, OS, Git commit và trạng thái thay đổi mã). Mỗi record được flush
ngay sau khi ghi. Không trộn số liệu từ các máy khác với máy của Tiến.
RAM trong metadata là dung lượng máy; chưa đo peak RSS của từng solver.
Metadata còn lưu đường dẫn/checksum runtime CPLEX và CP Optimizer để phân
biệt runtime Studio đã nâng với Community có cùng phiên bản package Python.

## Tổng hợp kết quả

```powershell
.venv/Scripts/python.exe scripts/summarize_results.py --input results/raw/TEN_MOI.jsonl --output results/summary/comparison-methods.csv
.venv/Scripts/python.exe scripts/summarize_results.py --input results/raw/TEN_MOI.jsonl --group-by instance --output results/summary/comparison-instances.csv
.venv/Scripts/python.exe scripts/summarize_results.py --input results/raw/TEN_MOI.jsonl --group-by class --output results/summary/comparison-families.csv
```

Thay `TEN_MOI.jsonl` bằng file vừa chạy. `--group-by class` giữ riêng các họ
GEOM/GEOMa/GEOMb, `real_world_mscap` và `synthetic_erdos_renyi`.

Mẫu số của `proof_rate` gồm mọi lượt chạy, bao gồm timeout và lỗi license.
CSV giữ số lượng từng trạng thái, số lượt có incumbent, thời gian của tất
cả lượt và riêng các lượt không lỗi, kích thước mô hình và loại lỗi. Trung
bình objective chỉ tính khi có nghiệm đã kiểm tra và ghi rõ số lượng nghiệm;
không dùng trung bình objective giữa các instance khác nhau để xếp hạng.
Peak RSS để trống khi chưa đo; không dùng dung lượng RAM máy thay thế.
Record trùng run/instance/method/repeat bị từ chối để tránh đếm hai lần.
File CSV có sẵn được bảo vệ, cần chọn tên mới cho lượt tổng hợp khác.

## Dữ liệu và kiểm tra nguồn

```powershell
.venv/Scripts/python.exe scripts/verify_dataset.py
.venv/Scripts/python.exe scripts/verify_dataset.py --data data/benchmark --verify-source
```

Lệnh đầu kiểm tra parser, danh sách file và thống kê manifest của cả 52 đồ thị;
đối chiếu checksum ở các manifest có lưu checksum (hiện là GEOM). Manifest
MS-CAP và random hiện chưa có checksum nguồn/JSON. Có thể chọn một bộ bằng
`--data THU_MUC`. Lệnh thứ hai chỉ áp dụng cho GEOM: tải `.col` từ COLOR02,
chuyển đổi và đối chiếu cạnh cùng checksum nguồn. `--update` và `--verify-source`
yêu cầu `--data data/benchmark`; chỉ dùng `--update --verify-source` khi chủ
động cập nhật manifest GEOM. Chi tiết tại [data/README.md](data/README.md) và
[data/benchmark/README.md](data/benchmark/README.md).

Chạy thử riêng một đồ thị với các engine CP/MIP, hỗ trợ tên trong cả ba bộ
benchmark và ví dụ nhỏ, hoặc truyền đường dẫn JSON trực tiếp:

```powershell
.venv/Scripts/python.exe scripts/test_solver.py all c25_1_d3 --timeout 5
```

Các script `generate_random_bcp.py` và `convert_mscap_to_bcp.py` là công cụ
tạo/import bộ mở rộng, không phải bước setup. Phạm vi tạo dữ liệu của chúng
được mô tả ở [data/README.md](data/README.md).

Kết quả thực nghiệm trong `results/raw/` và `results/summary/` được lưu trên
Git để nhóm tải về làm thống kê. Xem [results/README.md](results/README.md)
để chọn bộ 264 lượt đã xác minh và phân biệt các lượt chạy thử trước đó.
Các ví dụ nhỏ chỉ kiểm tra đúng/sai, không thay cho bộ benchmark lớn.
Mẫu báo cáo và yêu cầu công bố dữ liệu nằm trong [report/README.md](report/README.md).
