# Kế hoạch triển khai 16 cấu hình SAT

> Tài liệu lịch sử của đợt mở rộng ban đầu. Bộ benchmark hiện tại chỉ đăng
> ký **9 SAT + 4 CP/MIP trên 33 GEOM**; các số liệu và ma trận bên dưới
> không còn là cấu hình chạy mặc định. Xem [quy trình hiện tại](experiment_protocol.md).

Phạm vi đã chốt: 4 encoding × 2 cách sử dụng solver × 2 cách tìm mức màu
= 16 SAT, cộng 4 engine CP/MIP thành 20 cấu hình. Backend chung là MiniSat22;
phản chiếu được dành cho công việc tiếp theo. Dataset hiện đã mở rộng và tinh
gọn về 51 đồ thị; xem [data/README.md](../data/README.md).

## Các bước

- [x] Thêm assignment sequential AMO và hybrid assignment–order.
- [x] Thêm binary search với cận chứng minh, assumptions tạm thời và ngân sách
  tìm kiếm cộng dồn; giữ nguyên repeated/incremental và tên baseline cũ.
- [x] Đăng ký đủ 20 method trong CLI; ghi rõ cấu hình SAT và số lần gọi solver
  trong JSONL, tổng hợp CSV và cập nhật hướng dẫn.
- [x] Kiểm tra encoding với vét cạn, binary search sau UNSAT và timeout,
  assumptions tăng/giảm, rồi chạy toàn bộ test và kiểm tra tích hợp.

Xuất bản sau kiểm tra: đối chiếu kết quả, commit và push lên `origin/kmt`.

## Kết quả kiểm tra triển khai

- Toàn bộ 233 test đạt; không có test bị skip trên máy thực nghiệm.
- 6 ví dụ × 20 cấu hình = 120 OPTIMAL, ngân sách 2 giây/lượt.
- GEOM20b × 20 cấu hình = 20 OPTIMAL, cùng objective 13, ngân sách 2 giây/lượt.
- GEOM120b × 20 cấu hình = 17 TIMEOUT và 3 FEASIBLE, ngân sách 0,1 giây/lượt;
  cả 20 đều có nghiệm hợp lệ. Mục đích là kiểm tra mô hình lớn và timeout.
- Đã đối chiếu checksum, đủ ma trận, mọi nghiệm, cận giữa các solver và cả
  sáu CSV với JSONL gốc. Xác nhận tại `results/summary/sat16-smoke-validation.json`.

Các lượt mới chạy mã triển khai commit `12f2383`; metadata gốc giữ
`git_dirty=true` vì có file kết quả và tài liệu local chưa commit tại thời
điểm chạy. Chưa chạy thực nghiệm dài đủ 51 instance hiện tại × 20 cấu hình; không
dùng các lượt smoke để kết luận cải tiến nào nhanh hơn.

## Ma trận cấu hình

| Encoding | Repeated giảm dần | Incremental giảm dần | Repeated binary | Incremental binary |
| --- | --- | --- | --- | --- |
| pairwise | sat-pairwise-repeated | sat-pairwise-incremental | sat-pairwise-repeated-binary | sat-pairwise-incremental-binary |
| sequential | sat-sequential-repeated | sat-sequential-incremental | sat-sequential-repeated-binary | sat-sequential-incremental-binary |
| order | sat-order-repeated | sat-order-incremental | sat-order-repeated-binary | sat-order-incremental-binary |
| hybrid | sat-hybrid-repeated | sat-hybrid-incremental | sat-hybrid-repeated-binary | sat-hybrid-incremental-binary |

Bốn engine còn lại: `cplex-cp`, `cplex-mip`, `gurobi-mip`, `cp-sat`.

## Điều kiện hoàn tất

Mọi encoding phải tương đương với BCP trên các trường hợp vét cạn; cả 16
cấu hình phải tìm cùng optimum trên ví dụ nhỏ và GEOM20b. Timeout phải giữ
incumbent hợp lệ và cận đã chứng minh. Các kiểm tra tích hợp ngắn trên GEOM
không được diễn giải thành bảng xếp hạng thực nghiệm dài.
