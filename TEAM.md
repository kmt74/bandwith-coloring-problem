# Nhóm thực hiện

Khoa Công nghệ Thông tin, Trường Đại học Công nghệ, Đại học Quốc gia Hà Nội.

| Thành viên | Mã sinh viên | Email | Phụ trách chính |
| --- | --- | --- | --- |
| Khúc Minh Tiến | 24021639 | 24021639@vnu.edu.vn | Mã hóa Hybrid, tìm kiếm nhị phân mở rộng, môi trường và chạy thực nghiệm; tổng hợp, vẽ biểu đồ và phân tích kết quả |
| Đoàn Trọng Nghĩa | 24021583 | 24021583@vnu.edu.vn | Hai mã hóa bắt buộc Pairwise và Order; Repeated SAT và Incremental SAT giảm dần; kiểm thử và phân tích các cấu hình SAT bắt buộc |
| Nguyễn Ngọc Thắng | 24021623 | 24021623@vnu.edu.vn | Dữ liệu GEOM, kiểm tra phép tô và cận; bốn đối chứng CP Optimizer, CPLEX MIP, Gurobi MIP và OR-Tools CP-SAT; kiểm thử và phân tích đối chứng |

Các thành viên cùng rà soát mô hình, kết quả và bản thảo. Phân công mô tả vai trò chính, cập nhật ngày 08/12/2026 theo thống nhất của nhóm. Bảng công việc và sản phẩm chi tiết nằm trong [báo cáo](report/paper/main.pdf) và [nguồn bảng phân công](report/paper/tables/tab_contributions.tex). Repeated/Incremental là phần bắt buộc do Nghĩa phụ trách; phần Hybrid và chiến lược nhị phân mở rộng do Tiến phụ trách.

## Quy tắc thực nghiệm

Các đợt chính thức chạy trên máy của Tiến. Những máy khác dùng để phát triển, kiểm tra đúng/sai trên đồ thị nhỏ và tái phân tích dữ liệu đã lưu. Các lượt phục hồi MiniSat22 bằng Docker Linux được ghi rõ môi trường thực tế trong JSONL; báo cáo hiện tại gộp đủ 33 đồ thị và 165 lượt mỗi cấu hình, với giả định ảnh hưởng của khác biệt môi trường không đáng kể.

Bộ kết quả gồm năm đợt 33 đồ thị × 13 cấu hình, tổng 2.145 lượt. Mỗi cấu hình dùng một luồng và 90 giây giải. Giữ nguyên dữ liệu đo, metadata và lịch sử khôi phục. Khi cần đo mới, tạo tệp đầu ra mới, lưu commit cùng cấu hình máy và kiểm tra nghiệm độc lập trước khi tổng hợp.

Xem [quy trình thực nghiệm](report/experiment_protocol.md), [chỉ mục kết quả](results/README.md) và [hướng dẫn tái tạo báo cáo](report/paper/README.md).
