# Bộ dữ liệu BCP hiện tại

| Thư mục | Số đồ thị | Nội dung |
| --- | ---: | --- |
| `benchmark/` | 33 | COLOR02 GEOM, 20–120 đỉnh |
| `examples/` | 6 | Ví dụ nhỏ để kiểm tra đúng/sai, chọn chạy riêng |

`--data all` mặc định của `scripts/run_coursework_13.py` và
`scripts/run_benchmark.py` chọn toàn bộ **33 GEOM**. Discovery đọc JSON đệ
quy trong mọi thư mục `data/benchmark*`, bỏ manifest và ví dụ. MS-CAP và
Erdős–Rényi đã được loại khỏi bộ hiện tại; các generator cũ không còn là
bước setup. Không có instance `ER_n400_p0.5_w30_s42`.

```powershell
.venv/Scripts/python.exe scripts/run_coursework_13.py --dry-run
.venv/Scripts/python.exe scripts/verify_dataset.py
```

Lệnh đầu xác nhận 264 lượt baseline + 165 lượt mở rộng = 429 với một lần
lặp. Lệnh sau đối chiếu parser, manifest, checksum và thống kê đồ thị.

Nguồn/chuyển đổi GEOM tại [benchmark/README.md](benchmark/README.md).
[Manifest](benchmark/manifest.json) lưu URL `.col`, checksum JSON/nguồn,
thống kê trọng số và trạng thái license. Chuyển đổi bỏ self-loop/trọng số
đỉnh multicoloring, đổi chỉ số về 0-based và chuẩn hóa cạnh vô hướng.

Có thể tải và đối chiếu nguồn bằng:

```powershell
.venv/Scripts/python.exe scripts/verify_dataset.py --data data/benchmark --verify-source
```

Đối chiếu nguồn cần mạng. Kiểm tra manifest thường không cần mạng.
