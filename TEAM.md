# Nhóm thực hiện

Khoa Công nghệ Thông tin, Trường Đại học Công nghệ, Đại học Quốc gia Hà Nội.

| Thành viên | Mã sinh viên | Email | Phụ trách chính |
| --- | --- | --- | --- |
| Khúc Minh Tiến | 24021639 | 24021639@vnu.edu.vn | Dữ liệu, môi trường, chạy và kiểm tra thực nghiệm |
| Đoàn Trọng Nghĩa | 24021583 | 24021583@vnu.edu.vn | Mã hóa SAT, kiểm thử và phân tích kết quả |
| Nguyễn Ngọc Thắng | 24021623 | 24021623@vnu.edu.vn | CP/MIP, đối chiếu kết quả và báo cáo |

Các thành viên cùng rà soát mô hình, kết quả và bản thảo. Phân công mô tả vai trò chính; chi tiết thay đổi mã được lưu trong lịch sử Git.

## Quy tắc thực nghiệm

Các đợt chính thức chạy trên máy của Tiến. Những máy khác dùng để phát triển, kiểm tra đúng/sai trên đồ thị nhỏ và tái phân tích dữ liệu đã lưu. Các lượt phục hồi MiniSat22 bằng Docker Linux được ghi rõ môi trường thực tế trong JSONL; báo cáo hiện tại gộp đủ 33 đồ thị và 165 lượt mỗi cấu hình, với giả định ảnh hưởng của khác biệt môi trường không đáng kể.

Bộ kết quả gồm năm đợt 33 đồ thị × 13 cấu hình, tổng 2.145 lượt. Mỗi cấu hình dùng một luồng và 90 giây giải. Giữ nguyên dữ liệu đo, metadata và lịch sử khôi phục. Khi cần đo mới, tạo tệp đầu ra mới, lưu commit cùng cấu hình máy và kiểm tra nghiệm độc lập trước khi tổng hợp.

Xem [quy trình thực nghiệm](report/experiment_protocol.md), [chỉ mục kết quả](results/README.md) và [hướng dẫn tái tạo báo cáo](report/paper/README.md).
