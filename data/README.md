# Bộ dữ liệu BCP hiện tại

| Thư mục | Số đồ thị | Nội dung |
| --- | ---: | --- |
| `benchmark/` | 33 | COLOR02 GEOM, 20–120 đỉnh |
| `benchmark_real/` | 5 | MS-CAP/BMCP chuyển thành BCP, 167–1.034 đỉnh |
| `benchmark_random/` | 13 | Erdős–Rényi, 100/200/400 đỉnh, seed và tham số trong manifest |
| `examples/` | 6 | Ví dụ viết tay để kiểm tra đúng/sai, chọn chạy riêng |

**51 đồ thị benchmark** được chọn bởi `--data all` hoặc khi bỏ `--data` ở
`scripts/run_all.py` và `scripts/run_benchmark.py`. Discovery đọc JSON đệ quy
trong mọi thư mục `data/benchmark*`, bỏ qua `manifest.json` và giữ thứ tự đường
dẫn. Bộ benchmark mới theo cùng quy ước tên sẽ được nhận tự động. Dữ liệu sai
hoặc ID trùng bị từ chối trước khi tạo kết quả. `--data data/examples` chọn
các ví dụ; `--data data` đọc cả benchmark và ví dụ.

Instance `ER_n400_p0.5_w30_s42` đã được loại khỏi file JSON, manifest và bộ
benchmark vì pairwise incremental cần khoảng 1,65 tỷ clause; chỉ các danh
sách clause Python đã khoảng 110,6 GiB. Script sinh dữ liệu cũng bỏ tổ hợp
`n=400, p=0.5, weight_max=30, seed=42` để không tự tạo lại instance này.

```powershell
.venv/Scripts/python.exe scripts/run_all.py --dry-run --repeats 3 --time-limit 60
.venv/Scripts/python.exe scripts/verify_dataset.py
```

Lệnh đầu xác nhận 51 × 20 × 3 = 3.060 lượt và liệt kê các instance, không gọi
solver hay tạo kết quả. Lệnh sau kiểm tra mọi file qua parser chung, đối chiếu
danh sách file và thống kê manifest. GEOM có thêm checksum JSON/nguồn; các
manifest mới của MS-CAP và random hiện chưa lưu checksum. Kiểm tra manifest
không thay thế đối chiếu nguồn và xác nhận license.

Nguồn/chuyển đổi GEOM được mô tả tại [benchmark/README.md](benchmark/README.md).
[Manifest MS-CAP](benchmark_real/manifest.json) lưu URL nguồn của từng instance;
mỗi trạm được mở thành các đỉnh theo demand bởi `scripts/convert_mscap_to_bcp.py`.
[Manifest random](benchmark_random/manifest.json) lưu `n`, `p`, `weight_max` và
seed; script `scripts/generate_random_bcp.py` dùng bộ sinh ngẫu nhiên riêng để
có thể tái tạo từ tham số. Bộ hiện tại còn 51 đồ thị sau khi loại thêm instance
quá lớn khỏi bộ 52 đã tinh gọn từ bộ 107 trước đó.

Hai script import/generate vẫn có phạm vi mở rộng ban đầu: converter tải 20
instance MS-CAP, generator tạo 53 tổ hợp random (bỏ cấu hình đã loại) và ghi
manifest vào thư mục
đích mặc định. Chúng không cần chạy khi setup hoặc benchmark dữ liệu đã commit;
chạy lại sẽ mở rộng tập đã chọn. Runner `all` luôn dựa trên JSON đang có, không
hard-code số 51.

Các kết quả 264 lượt và 160 lượt smoke đã lưu chỉ bao phủ phạm vi được mô tả
trong [results/README.md](../results/README.md), chưa phải thực nghiệm dài trên
toàn bộ 51 đồ thị × 20 cấu hình.
