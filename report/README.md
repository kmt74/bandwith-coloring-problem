# Báo cáo và tài liệu thực nghiệm

Tài liệu chính của Bài tập lớn 2 nằm trong `paper/`:

- [Báo cáo PDF Ver 6](paper/main.pdf): phương pháp, thiết kế, kết quả, giới hạn và hướng phát triển.
- [Bản thảo LaTeX](paper/main.tex) và [hướng dẫn tái tạo](paper/README.md).
- [Chi tiết mô hình](model_details.md): Pairwise, Order, Hybrid, CP và MIP.
- [Quy trình thực nghiệm](experiment_protocol.md): chạy, tiếp tục checkpoint, kiểm tra và tổng hợp.
- [Chỉ mục kết quả](../results/README.md): năm đợt, 2.145 bản ghi và lịch sử khôi phục.
- [Biên bản năm đợt](../results/diagnostics/five-experiments-audit.json): checksum và đối chiếu nguồn.
- [Nguồn dữ liệu](../data/README.md): 33 đồ thị GEOM và phép chuyển đổi.

Báo cáo so sánh 13 cấu hình trên 33 đồ thị, lặp năm đợt với seed 47, 74, 47, 36, 113. Chất lượng dùng 165 lượt/cấu hình. So sánh thời gian cũng dùng đủ 33 đồ thị và 165 lượt/cấu hình, gộp các lượt khôi phục Linux theo giả định ảnh hưởng môi trường không đáng kể. Các số đo được giữ nguyên. Tổng Wall của 2.145 bản ghi cuối là 81.219,10 giây, không gồm lượt đã thay thế.

Dữ liệu gốc và biên bản khôi phục được giữ trong `results/`. Các kế hoạch thăm dò, bảng và hình đã được thay thế không còn nằm trong bộ tài liệu hiện tại.
