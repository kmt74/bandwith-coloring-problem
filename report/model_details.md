# Mô hình và trạng thái kết quả

## Miền chung

Mọi engine dùng màu nguyên từ 1 đến UB. UB và incumbent ban đầu lấy từ
cùng thuật toán first-fit có trọng số; nghiệm này được validator độc lập
kiểm tra. LB bằng trọng số cạnh lớn nhất cộng 1 (hoặc 0/1 trên đồ thị không
cạnh). Không đưa optimum đã biết của các ví dụ vào solver làm chứng nhận.

## Bốn cấu hình SAT

Assignment dùng `x[v,i]` biểu thị màu i: một clause at-least-one, các clause
pairwise at-most-one và clause cấm từng cặp màu vi phạm cạnh. Không thay
pairwise AMO bằng encoding cardinality khác.

Order dùng `y[v,i] = (c(v) <= i)` với ngưỡng 0 là false và UB là true.
Các clause đơn điệu đảm bảo một điểm chuyển từ false sang true cho mỗi
đỉnh. Clause khoảng cách được mô tả trong `order_threshold.py` và được
đối chiếu SAT/UNSAT bằng vét cạn trên các đồ thị nhỏ.

Repeated tạo CNF và một MiniSat22 mới cho mỗi mức màu. Incremental tạo CNF
trên miền UB một lần và giữ nguyên MiniSat22: pairwise cấm các biến màu
lớn hơn mức thử bằng assumptions âm; order dùng assumption `y[v,k]`.
Không biến assumptions thành các clause vĩnh viễn có thể làm sai mức thử.

Tìm kiếm bắt đầu ở `objective(incumbent)-1`. Nghiệm SAT được giải mã và
kiểm tra, sau đó thử nhỏ hơn màu lớn nhất thực sự của nghiệm. UNSAT chứng
minh incumbent hiện có tối ưu; chạm LB cũng là một chứng minh hợp lệ.
Kết quả unknown/ngắt giờ luôn giữ trạng thái TIMEOUT, cùng incumbent và
LB hiện có; không diễn giải unknown thành UNSAT.

Các lời gọi `solve_limited(expect_interrupt=True)` được ngắt bằng timer.
Timer được cancel/join trước khi clear interrupt hoặc xóa solver để tránh
truy cập solver sau khi giải phóng. SAT chạy một worker; seed điều khiển
cực tính ban đầu. MiniSat22 được chọn vì API hỗ trợ giới hạn bằng interrupt.
Xem [tài liệu PySAT](https://pysathq.github.io/docs/html/api/solvers.html).

## CP Optimizer và CP-SAT

Biến màu c[v] và biến K đều nguyên, `K >= c[v]`, mục tiêu min K. CP Optimizer
dùng ràng buộc `abs(c[u]-c[v]) >= w`. CP-SAT dùng một biến Boolean chọn một
trong hai chiều `c[u]-c[v] >= w` hoặc `c[v]-c[u] >= w`. Hai cách biểu diễn
có cùng tập nghiệm nguyên. Cả hai nhận incumbent tham lam làm starting
point/hint, cùng số worker, seed và giới hạn tìm kiếm.

## Hai engine MIP

CPLEX và Gurobi dùng chung `AssignmentModel` để tránh khác biệt mô hình:

```text
x[v,i] binary; K integer in [LB, UB]
sum_i x[v,i] = 1                          for every v
sum_i i*x[v,i] - K <= 0                   for every v
x[u,i] + sum_{j: |i-j|<w} x[v,j] <= 1     for every edge (u,v,w), color i
minimize K
```

Với exactly-one ở v, tổng trên khoảng xung đột chỉ có giá trị 0 hoặc 1.
Nếu x[u,i]=1, tổng buộc bằng 0; nếu x[u,i]=0, bất đẳng thức tự thỏa. Vì vậy
việc gộp các cặp màu cấm là chính xác trên nghiệm nguyên. Hai engine có cùng
số biến `n*UB+1` và số hàng `2*n+|E|*UB`, cùng MIP start và optimality gap 0.

Đọc nghiệm chỉ khi engine xác nhận có primal incumbent, rồi kiểm tra lại
từng cạnh. Bound số thực được làm tròn lên một cách bảo thủ vì objective
nguyên. Trạng thái optimal của engine chỉ được nhận khi bound đóng khoảng
cách với objective. Lỗi license là ERROR/ LICENSE, không thay bằng nghiệm
từ engine khác và không ghi thành TIMEOUT hoặc INFEASIBLE.

## Đo và tổng hợp

`time_limit_s` giới hạn tổng thời gian các lời gọi SAT solve hoặc thời gian
tìm kiếm engine CP/MIP. Dựng mô hình được cộng riêng; với repeated, đây là
tổng thời gian dựng qua mọi mức. Kích thước SAT là mô hình lớn nhất từng
dựng, không phải tổng số biến của các solver đã xóa. Wall time gồm toàn bộ
lời gọi adapter. Các engine chạy tuần tự trên máy Tiến, không chạy song song.

JSONL giữ mọi lượt thử, trạng thái và lỗi, seed, checksum dữ liệu/runtime,
thời gian và số đo mô hình. CSV dùng tất cả lượt làm mẫu số proof rate, giữ
riêng số timeout và lỗi môi trường/license. Thời gian được ghi cả trên mọi
lượt và riêng tập không lỗi; mean objective chỉ tính trên nghiệm đã kiểm
tra. Không suy ra peak RSS từ dung lượng RAM máy.
