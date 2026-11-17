# Benchmark instances: COLOR02 GEOM

Bộ dữ liệu có 33 đồ thị, từ 20 đến 120 đỉnh, thuộc ba họ GEOMn/GEOMna/GEOMnb.
Đây là bộ GEOM trong tổng [52 đồ thị benchmark hiện tại](../README.md).
Chọn riêng GEOM bằng `--data data/benchmark`; `--data all` chạy cả MS-CAP và random.
Nguồn: [COLOR02 instance index](https://mat.tepper.cmu.edu/COLOR02/INSTANCES/).
Từng URL tải `.col`, checksum nguồn/JSON và thống kê nằm trong
[manifest.json](manifest.json). Toàn bộ 33 JSON đã được đối chiếu với tệp gốc.

Công cụ [convert_geom_to_json.py](../../scripts/convert_geom_to_json.py)
chuyển từ `datasetBCP/dataset_geom/*.col`:

1. Bỏ self-loop và trọng số đỉnh, vốn phục vụ biến thể multicoloring.
2. Đổi chỉ số đỉnh từ 1-based sang 0-based.
3. Chuẩn hóa cạnh vô hướng `u < v`, sắp xếp và gộp cạnh trùng. Converter cũ
   giữ trọng số lớn nhất nếu xung đột; parser JSON của dự án từ chối xung đột.
4. Giữ ID, số đỉnh và thông tin nguồn. Không thay đổi trọng số cạnh còn lại.

Không tìm thấy tuyên bố license rõ ràng trong chỉ mục nguồn hoặc header các
instance đã kiểm tra; manifest ghi `UNSPECIFIED`, không suy diễn thành một
license mã nguồn mở. Nguồn tải công khai và checksum cho phép đối chiếu lại.
Các tệp `.col` gốc chưa được lưu trong repository; script xác minh tải chúng
vào thư mục tạm, so sánh bản chuyển đổi và kiểm tra checksum rồi dọn thư mục.

```powershell
.venv/Scripts/python.exe scripts/verify_dataset.py --data data/benchmark
.venv/Scripts/python.exe scripts/verify_dataset.py --data data/benchmark --verify-source
```

Lệnh mặc định không dùng mạng, kiểm tra parser, danh sách file, checksum và
các thống kê trong manifest. `--update --verify-source` tái tạo thông tin
manifest sau khi xác minh nguồn, dùng khi chủ động cập nhật dữ liệu.

Không dùng các ví dụ viết tay trong `data/examples/` làm benchmark lớn.
