# Dữ liệu và quy trình thực nghiệm

## Bài toán và dữ liệu

Đồ thị vô hướng có trọng số nguyên dương, đỉnh đánh số từ 0. Màu là số
nguyên dương; mỗi cạnh `(u,v,w)` yêu cầu `abs(c[u]-c[v]) >= w`. Mục tiêu là
màu lớn nhất. Nghiệm được kiểm tra độc lập với engine trước khi công nhận.

Bộ thực nghiệm hiện có **52 đồ thị**: 33 GEOM, 5 MS-CAP thực tế và 14
Erdős–Rényi ngẫu nhiên. Sáu ví dụ nhỏ chỉ dùng kiểm tra đúng/sai và chọn chạy
riêng. Danh sách bộ dữ liệu tại [data/README.md](../data/README.md).

Phần GEOM có 33 đồ thị của COLOR02, từ 20 đến 120 đỉnh.
Nguồn tải gốc là [COLOR02](https://mat.tepper.cmu.edu/COLOR02/INSTANCES/).
[Manifest](../data/benchmark/manifest.json) lưu URL từng `.col`, checksum
SHA-256 của nguồn và JSON đã chuyển đổi, số đỉnh/cạnh, mật độ và thống kê
trọng số. Chưa tìm thấy license rõ ràng trong chỉ mục hoặc header; manifest
ghi `UNSPECIFIED`.

Chuyển đổi bỏ self-loop và trọng số đỉnh của biến thể multicoloring, đổi
chỉ số về 0-based và chuẩn hóa cạnh vô hướng. Cả 33 JSON đã được đối chiếu
với cạnh trong tệp nguồn tải lại. Git cố định LF cho JSON để checksum không
đổi khi checkout trên các hệ điều hành khác nhau. Các ví dụ viết tay dùng
kiểm tra đúng/sai, không tham gia bộ thực nghiệm lớn.

## Quy trình cho phép so sánh đầy đủ

1. Có 20 cấu hình: 16 SAT và 4 CP/MIP, dùng chung `WeightedGraph` và `SolverResult`.
   Hai engine MIP dùng chung đặc tả assignment và miền màu. SAT repeated và
   incremental giữ nguyên encoding để so sánh cách tái sử dụng solver.
   Cả hai hỗ trợ descending/binary trên 4 encoding, cùng MiniSat22 và không
   phá đối xứng. Các tên cũ vẫn là descending; tên binary thêm `-binary`.
2. Cài môi trường từ `uv.lock` bằng `scripts/setup_environment.py`, chạy test
   và kiểm tra engine/license. Runtime CPLEX trên máy đã được nâng từ bản
   PyPI Community sang Studio 22.2 đã cài; kiểm tra 1100 biến đã chạy được.
3. Dùng máy của Tiến, chạy tuần tự, 1 worker cho mọi cấu hình. Chốt thời
   gian, số lần lặp, tập instance và seed trước khi lấy số liệu chính thức.
   Ghi CPU, RAM máy, OS, Python, phiên bản engine, commit và trạng thái mã.
4. Mỗi instance/repeat dùng cùng cận màu tham lam, cùng seed cho mọi method.
   Repeat `r` dùng seed `42+r`. Ngân sách là thời gian tìm kiếm của engine;
   lưu riêng thời gian dựng, thời gian giải và tổng wall time của adapter.
5. Validator kiểm tra đủ đỉnh, miền màu, từng cạnh và objective. Ghi/flush
   mỗi kết quả thành một dòng JSONL, kèm checksum instance và run ID.
6. Khi tổng hợp, giữ mẫu số là toàn bộ lượt chạy. Phân biệt OPTIMAL,
   FEASIBLE, TIMEOUT và ERROR; lỗi license/môi trường không được coi là
   thuật toán đã chứng minh vô nghiệm. Không lấy trung bình thời gian chỉ
   trên tập giải được rồi suy rộng ra cả bộ dữ liệu.

Lệnh chạy trọn quy trình, có kiểm tra môi trường và xuất CSV:

```powershell
python scripts/run_all.py --dry-run --repeats 3 --time-limit 60 --seed 42
python scripts/run_all.py --data all --repeats 3 --time-limit 60 --seed 42 --output results/raw/all-methods.jsonl
```

Thông số 3 lần lặp/60 giây trên là cấu hình khởi đầu có thể tái lập, chưa
được tuyên bố là thiết kế thực nghiệm cuối cùng của nhóm. Chưa đo peak RSS
của solver; `ram_bytes` trong metadata là dung lượng RAM của máy.

`--data all` là mặc định, đọc JSON trong mọi thư mục `data/benchmark*`, bỏ
qua manifest và ví dụ nhỏ. Một JSONL chung và hai CSV bao phủ tất cả các bộ.
`--dry-run` kiểm tra dữ liệu và in danh sách/số lượt mà không setup hoặc giải.

Với ma trận hiện tại, 52 × 20 × 3 = 3.120 lượt, tối đa danh nghĩa 52 giờ
tìm kiếm ở ngân sách 60 giây nếu không có lượt dừng sớm; cộng riêng build
time. JSONL ghi `sat_configuration`, `num_sat_calls`; CSV thêm trung bình
số lần gọi SAT. Các kết quả 264 lượt bên dưới chỉ thuộc 8 cấu hình ban đầu,
không được gọi là bộ đầy đủ cho ma trận 20 cấu hình mới.

## Kiểm tra tích hợp ma trận 20 cấu hình

Mã triển khai `12f2383` vượt qua 233 test. Lệnh `run_all.py --skip-setup`
đã chạy đủ 20 cấu hình theo tuần tự, seed 42 và 1 worker trên:

| Dữ liệu | Ngân sách tìm kiếm mỗi lượt | Kết quả |
| --- | --- | --- |
| 6 ví dụ | 2 giây | 120 OPTIMAL, đúng optimum tham chiếu |
| GEOM20b | 2 giây | 20 OPTIMAL, objective 13 |
| GEOM120b | 0,1 giây | 17 TIMEOUT, 3 FEASIBLE, mọi lượt có nghiệm |

Không có ERROR. Đã kiểm tra lại nghiệm, checksum, đủ 20 method/instance,
cận giữa các solver và sáu CSV được tạo. Kết quả mới nằm ở
`results/raw/sat16-*-smoke.jsonl`, xác nhận tại
`results/summary/sat16-smoke-validation.json`. Metadata gốc giữ nguyên
`git_dirty=true` do artifact local chưa commit khi chạy. Lượt GEOM120b có
ngân sách rất ngắn để kiểm tra mô hình lớn và timeout; không dùng để xếp
hạng. Thực nghiệm dài đủ 52 đồ thị hiện tại × 20 cấu hình vẫn cần chạy riêng.

## Kiểm tra CP-SAT trước khi hoàn thiện đủ 8 cấu hình

Đã chạy CP-SAT với đủ 33 instance, 1 lần lặp, seed 42, 1 worker và ngân sách
tìm kiếm 3 giây/instance. Kết quả: 18 OPTIMAL, 15 FEASIBLE, không có ERROR;
cả 33 nghiệm đều qua validator và checksum đầu vào được kiểm tra lại.

Kết quả nằm tại `results/raw/cp-sat-kmt-verified.jsonl`, kiểm tra môi trường
tại `results/raw/environment-kmt.json`; các tệp này đã được đưa vào Git để
nhóm tải về. Đây là lượt kiểm tra tích hợp ngắn, chưa phải bảng so sánh
8 cấu hình cho bài báo. Các engine SAT, CP-SAT, CPLEX MIP, Gurobi MIP và
CP Optimizer đều giải được mô hình kiểm tra nhỏ; việc này chưa xác nhận
license không giới hạn cho benchmark lớn.

## Máy kiểm tra

CPU Intel Core i7-13700H, 14 core / 20 logical processor, RAM hệ thống
31.7 GiB, Microsoft Windows 11 Home 10.0.26200. Python của `.venv`
là 3.11.15. Runtime/package: MiniSat22 qua python-sat 1.9.dev21, OR-Tools
9.15.6755, CPLEX Studio 22.2 (package 22.2.0.1), DOcplex 2.32.264 và Gurobi
13.0.3. Metadata JSONL lưu phiên bản, commit/trạng thái mã và checksum các
runtime IBM để phân biệt bản Studio với bản Community.

## Kiểm tra đầy đủ 33 instance x 8 cấu hình

Sau khi nối runtime Studio, đã chạy một lần lặp trên cả 33 GEOM, seed 42,
1 worker và ngân sách tìm kiếm 1 giây/lượt. Cả 264 lượt hoàn tất, không có
ERROR hoặc INFEASIBLE. Mọi lượt đều có incumbent qua validator, kể cả các
lượt TIMEOUT; trạng thái TIMEOUT không được xem là chứng nhận tối ưu.

| Method | OPTIMAL | FEASIBLE | TIMEOUT | ERROR |
| --- | ---: | ---: | ---: | ---: |
| cp-sat | 15 | 17 | 1 | 0 |
| cplex-cp | 13 | 20 | 0 | 0 |
| cplex-mip | 2 | 31 | 0 | 0 |
| gurobi-mip | 4 | 29 | 0 | 0 |
| sat-order-incremental | 19 | 0 | 14 | 0 |
| sat-order-repeated | 20 | 0 | 13 | 0 |
| sat-pairwise-incremental | 10 | 0 | 23 | 0 |
| sat-pairwise-repeated | 10 | 0 | 23 | 0 |
| Tổng | 93 | 97 | 74 | 0 |

Đã kiểm tra lại checksum của mọi instance và runtime IBM, hợp đồng kết quả,
mọi đỉnh/cạnh, và tính nhất quán giữa các engine: các nghiệm OPTIMAL của cùng
instance phải bằng nhau; không có cận dưới vượt nghiệm khả thi tốt nhất của
bất kỳ engine nào. Bộ test có 155 test đều đạt. Lệnh `run_all.py` mặc định,
bao gồm tự chuẩn bị môi trường và xuất CSV, cũng đã được chạy lại trên
GEOM20b: cả 8 cấu hình chứng minh optimum 13.

Các artifact được lưu trong Git:

- `results/raw/all-configs-geoms-verified.jsonl`: 264 kết quả gốc.
- `results/summary/all-configs-geoms-verified-methods.csv`: 8 dòng tổng hợp.
- `results/summary/all-configs-geoms-verified-instances.csv`: 264 dòng theo instance.
- `results/summary/all-configs-validation.json`: xác nhận kiểm tra chéo.
- `results/raw/environment-full-runtime.json`: cấu hình môi trường hiện tại.

Đây là kiểm tra tích hợp ngắn, không dùng một lần lặp/ngân sách 1 giây để
kết luận xếp hạng hiệu năng cuối cùng. Dựng lại CNF pairwise có thể tốn nhiều
thời gian ngoài ngân sách tìm kiếm; cần xem build time và wall time cùng với
solve time trong CSV. Báo cáo chính thức nên dùng cấu hình đã chốt trước,
nhiều lần lặp và giữ nguyên các trường hợp timeout trong mẫu số.
