# Kết quả full gần nhất

Chỉ giữ một file dữ liệu:
[coursework-5a3319bb699b-full.jsonl](raw/coursework-5a3319bb699b-full.jsonl).

Đợt thực nghiệm hoàn tất và được kiểm tra lại ngày 21/11/2026:
**33 GEOM × 13 cấu hình × 1 lần lặp = 429 lượt duy nhất**.
Seed **47**, **1 worker**, timeout **tìm kiếm 90 giây/lượt**; dựng mô hình
không có timeout. Ma trận gồm pairwise/order/hybrid × repeated descending,
incremental descending, incremental binary, cộng CP Optimizer, CPLEX MIP,
Gurobi MIP và CP-SAT. Mỗi cấu hình có đúng 33 kết quả.

| Trạng thái kết quả sau khôi phục | Số lượt |
| --- | ---: |
| OPTIMAL | 268 |
| FEASIBLE | 65 |
| TIMEOUT có incumbent hợp lệ | 96 |
| ERROR chưa xử lý | 0 |
| Tổng | 429 |

Mọi coloring đều được kiểm tra độc lập trên đồ thị gốc. Đã đối chiếu
checksum, đúng ma trận, seed/timeout/worker và tính nhất quán của objective
tối ưu/cận giữa các engine; không có lượt thiếu, thừa hoặc trùng.

## Lượt chạy lại và nguồn dữ liệu

Bốn lượt ban đầu bị native access violation `0xC0000005` khi dùng MiniSat22
trên Windows từng được khôi phục bằng MiniSatGH. Theo yêu cầu dùng đúng
MiniSat22, cả bốn đã được chạy lại thành công trên **Docker Linux**, giữ
PySAT **1.9.dev21** và cùng encoding/search/seed/ngân sách:

- GEOM90b / sat-order-repeated.
- GEOM100a / sat-hybrid-incremental.
- GEOM80b / sat-hybrid-incremental-binary.
- GEOM90a / sat-hybrid-incremental-binary.

| Đồ thị / cấu hình | Kết quả MiniSat22 Linux | Objective | Solve (s) | Wall (s) |
| --- | --- | ---: | ---: | ---: |
| GEOM90b / order repeated | OPTIMAL | 69 | 25.869 | 28.140 |
| GEOM100a / hybrid incremental | TIMEOUT | 67 | 90.001 | 91.010 |
| GEOM80b / hybrid incremental binary | OPTIMAL | 60 | 5.243 | 6.040 |
| GEOM90a / hybrid incremental binary | OPTIMAL | 63 | 6.268 | 7.022 |

Toàn bộ **297 lượt SAT được chọn hiện dùng `backend=m22`**. Bốn lượt Linux
có `recovery_environment_change`; môi trường OS/Python/package thực tế
được ghi trong từng dòng. Giữ chúng riêng khi so sánh runtime với Windows.
Chúng không tạo thêm cấu hình trong ma trận 13. Nghiệm và thời gian dùng
MiniSatGH trước đó nằm trong `recovery_history`, cùng các trace lỗi native.

Thử bỏ timer và gọi `solve()` trực tiếp trên Windows vẫn tái hiện access
violation; chưa xác định được nguyên nhân ở mã native. Một bản thử
checkpoint trên Windows còn gặp khóa file đọc/ghi đồng thời; các lỗi đó
cũng được giữ trong lịch sử. Mã thử đã được gỡ, adapter tiếp tục dùng
cơ chế `thread-interrupt` ban đầu trên cả Windows và Linux.

GEOM110b / sat-hybrid-incremental được đo lại bằng MiniSat22 vì số đo cũ
chứa thời gian Windows Modern Standby, hơn 6 giờ. Kết quả mới là TIMEOUT
với nghiệm hợp lệ, tổng thời gian khoảng 90,6 giây. Không dùng số đo sleep
cũ để tổng hợp runtime.

Năm dòng được thay thế giữ toàn bộ kết quả trước đó trong
`recovery_history`, gồm nội dung trace native ở `native_diagnostic_text`
nếu có. `recovery_reason` ghi lý do đo lại. Các lần crash không bị đổi nhãn
thành TIMEOUT hoặc OPTIMAL. Số ERROR bằng 0 trong bảng là **kết quả sau
khôi phục**, không có nghĩa lần chạy ban đầu không gặp lỗi.

Các dòng còn lại giữ kết quả và metadata đo gốc. `run_id` vẫn là ID thật của
từng đợt/process; `experiment_id=coursework-5a3319bb699b` liên kết toàn bộ
429 dòng cùng thiết kế thí nghiệm.

## Kiểm tra lại

Báo cáo của chính đợt full này đã được tạo từ file gộp:

- [Log kết quả đã kiểm tra](diagnostics/coursework-5a3319bb699b-full-verified.log): 429 lượt được chọn, cả 297 lượt SAT đều dùng MiniSat22; có SHA-256 của file gốc. Đây là bản xuất từ JSONL, không phải transcript terminal trực tiếp.
- [Tổng hợp và chẩn đoán](diagnostics/coursework-5a3319bb699b-full-report.md): bảng chất lượng nghiệm, runtime và lịch sử khôi phục.
- [Summary theo cấu hình](summary/coursework-5a3319bb699b-full-methods.csv), [theo đồ thị](summary/coursework-5a3319bb699b-full-instances.csv), [theo nhóm GEOM](summary/coursework-5a3319bb699b-full-classes.csv).
- [Tách backend thực tế](summary/coursework-5a3319bb699b-full-backends.csv), [các lượt khôi phục](summary/coursework-5a3319bb699b-full-recoveries.csv), [chẩn đoán JSON](diagnostics/coursework-5a3319bb699b-full-diagnostics.json).

Chất lượng nghiệm dùng đủ 33 đồ thị. Các cột `paired_*` về runtime dùng
cùng 29 đồ thị cho cả 13 cấu hình, loại bốn đồ thị có lượt đo lại trên Linux
để giữ môi trường Windows chung cho so sánh. Gap là khoảng cách tới
nghiệm tốt nhất ghi nhận trên từng đồ thị; chỉ coi là gap tối ưu khi đồ
thị đó đã được chứng minh tối ưu. Chỉ có một lần lặp/seed.

Tạo lại toàn bộ summary và chẩn đoán (có kiểm tra dữ liệu trước khi xuất):

```powershell
.venv/Scripts/python.exe scripts/build_full_report.py
```

Từ thư mục gốc repo:

```powershell
.venv/Scripts/python.exe scripts/check_full_results.py
```

Lệnh chỉ đọc file, xác nhận lại nghiệm/checksum/ma trận và thông số, kiểm
tra rõ các lượt đổi backend/môi trường. Không tạo thêm artifact.

## Chạy lại bốn lượt bằng MiniSat22

Từ thư mục gốc repo trên Windows, dùng Docker Desktop ở chế độ Linux
containers (đã kiểm tra chạy được trên máy này):

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/rerun_full_minisat22_docker.ps1 -DryRun
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/rerun_full_minisat22_docker.ps1 -Apply
```

Script dựng image có PySAT 1.9.dev21, chạy tuần tự đúng bốn lượt cần phục
hồi, timeout tìm kiếm **90s/lượt**, seed **47**, **1 worker**, không timeout
build. Chỉ cập nhật full khi cả bốn lượt thành công và toàn bộ 429 kết quả
vượt kiểm tra; sau đó tạo lại summary/diagnostics. TIMEOUT có nghiệm hợp lệ
được chấp nhận; crash/ERROR không được thay vào full. File nguồn đổi trong
lúc chạy thì script từ chối ghi đè. Wrapper ngăn Windows sleep trong lúc
chạy và khôi phục trạng thái sau khi kết thúc.

Bỏ `-Apply` để xuất một file ứng viên trong diagnostics mà giữ nguyên
file full. Có thể chạy lại lệnh `-Apply` để đo lại đúng bốn lượt Linux;
các kết quả bị thay vẫn được giữ trong lịch sử.

File JSONL chứa đầy đủ coloring, objective/bound, thời gian build/solve/wall,
kích thước mô hình, thông tin SAT, môi trường và lịch sử khôi phục. Những
JSONL từng giai đoạn, CSV cũ, smoke test, log thử và kết quả cũ khác đã được
dọn theo yêu cầu sau khi file gộp vượt qua kiểm tra. Các đường dẫn log cũ
trong lịch sử là thông tin nguồn; nội dung trace cần thiết đã được nhúng
vào file gộp. README và các file `.gitkeep` là tài liệu/cấu trúc thư mục,
không phải các bộ kết quả khác.
