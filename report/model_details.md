# Mô hình và trạng thái kết quả

## Miền chung

Mọi engine dùng màu nguyên từ 1 đến UB. UB và incumbent ban đầu lấy từ
cùng thuật toán first-fit có trọng số; nghiệm này được validator độc lập
kiểm tra. LB bằng trọng số cạnh lớn nhất cộng 1 (hoặc 0/1 trên đồ thị không
cạnh). Không đưa optimum đã biết của các ví dụ vào solver làm chứng nhận.

## Mười sáu cấu hình SAT

Assignment dùng `x[v,i]` biểu thị màu i: một clause at-least-one, các clause
pairwise at-most-one và clause cấm từng cặp màu vi phạm cạnh. Đây là baseline.

Sequential assignment giữ cùng x, ALO và clause cạnh; thay AMO bằng bộ đếm
Sinz. Với mỗi đỉnh, đặt biến phụ `s[i]` cho i=1..K-1 sau toàn bộ ID của x:

```text
not x[1] or s[1]
not x[i] or s[i]                 i=2..K-1
not s[i-1] or s[i]               i=2..K-1
not x[i] or not s[i-1]           i=2..K-1
not x[K] or not s[K-1]
```

Với K >= 2, có K-1 biến phụ và 3K-4 clause AMO/đỉnh; K=1 không cần AMO.
Số clause cạnh không đổi. Thêm biến phụ không đảm bảo giải nhanh hơn; phải
đo cả build, solve, wall time và số lần gọi SAT.

Order dùng `y[v,i] = (c(v) <= i)` với ngưỡng 0 là false và UB là true.
Các clause đơn điệu đảm bảo một điểm chuyển từ false sang true cho mỗi
đỉnh. Clause khoảng cách được mô tả trong `order_threshold.py` và được
đối chiếu SAT/UNSAT bằng vét cạn trên các đồ thị nhỏ.

Hybrid dùng đồng thời x và y, `x[v,i] <=> (y[v,i] and not y[v,i-1])`.
Ba clause channeling, sau rút gọn hằng ở biên, là:

```text
not x[v,i] or y[v,i]
not x[v,i] or not y[v,i-1]
x[v,i] or not y[v,i] or y[v,i-1]
```

Giữ tính đơn điệu của y. Mỗi cạnh/màu có clause
`not x[u,i] or y[v,i-w] or not y[v,i+w-1]`. Exactly-one của x suy ra từ
điểm chuyển của y và channeling, nên không thêm pairwise AMO. Ngưỡng <=0
là false, ngưỡng >=K là true. Mô hình có nK+n(K-1) biến, O(K(n+m)) clause.

Repeated tạo CNF và một MiniSat22 mới cho mỗi mức màu. Incremental tạo CNF
trên miền UB một lần và giữ nguyên MiniSat22: pairwise/sequential cấm các
biến màu lớn hơn mức thử bằng assumptions âm; order/hybrid dùng `y[v,k]`.
Không biến assumptions thành các clause vĩnh viễn có thể làm sai mức thử.

Descending thử `objective(incumbent)-1`. Binary thử
`floor((LB+objective(incumbent)-1)/2)` trong khoảng chưa quyết định.
Nghiệm SAT được giải mã và kiểm tra, sau đó cập nhật objective bằng màu lớn
nhất thực sự. UNSAT tại k nâng LB lên k+1; binary tiếp tục tìm kiếm và có
thể tăng mức thử. Chỉ khi LB=objective mới trả OPTIMAL. Với descending,
UNSAT ở objective-1 đóng khoảng cách ngay.
Kết quả unknown/ngắt giờ luôn giữ trạng thái TIMEOUT, cùng incumbent và
LB hiện có; không diễn giải unknown thành UNSAT.

Các lời gọi `solve_limited(expect_interrupt=True)` được ngắt bằng timer.
Timer được cancel/join trước khi clear interrupt hoặc xóa solver để tránh
truy cập solver sau khi giải phóng. SAT chạy một worker; seed điều khiển
cực tính ban đầu. MiniSat22 được chọn vì API hỗ trợ giới hạn bằng interrupt.
Xem [tài liệu PySAT](https://pysathq.github.io/docs/html/api/solvers.html).

Ma trận là 4 encoding × repeated/incremental × descending/binary = 16.
Cùng một backend, cận ban đầu và không phá đối xứng. Tên method cũ được
giữ cho descending; binary thêm hậu tố `-binary`. Các kỹ thuật tham khảo:
[sequential AMO và Sinz](https://pysathq.github.io/docs/html/api/card.html),
[partial-ordering và hybrid cho BCP](https://arxiv.org/abs/2403.15961).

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

JSONL mới thêm `sat_configuration` và `num_sat_calls`. CSV báo trung bình
số lần gọi SAT trên các lượt không lỗi; dữ liệu cũ thiếu trường này được để
trống, không suy diễn thành 0. Không dùng số TIMEOUT để xếp hạng trực tiếp
vì CP/MIP có thể trả FEASIBLE khi hết thời gian mà vẫn có incumbent.
