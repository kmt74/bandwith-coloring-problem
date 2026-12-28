# Khảo sát Order và CP-SAT: 3600 giây tìm kiếm

Đợt 27–28/12/2026 chọn **6 map mà cả 13 cấu hình đều chưa chứng minh tối ưu
trong cả 5 đợt 90 giây**: GEOM100a/b, GEOM110a/b, GEOM120a/b. Chạy 3 cấu hình
Order và CP-SAT, seed 47, một luồng, solver trong tiến trình riêng.
**3600 giây chỉ áp dụng cho tổng thời gian tìm kiếm trong mỗi lượt**; build
không có timeout. Các lượt OPTIMAL dừng sớm; 8 lượt FEASIBLE/TIMEOUT đã dùng
hết khoảng 3600 giây tìm kiếm/lượt.

## Kết quả sau khôi phục

| Phương pháp | OPTIMAL | FEASIBLE | TIMEOUT | ERROR |
| --- | ---: | ---: | ---: | ---: |
| Order repeated descending | 5 | 0 | 1 | 0 |
| Order incremental descending | 5 | 0 | 1 | 0 |
| Order incremental binary | 4 | 0 | 2 | 0 |
| CP-SAT | 2 | 4 | 0 | 0 |
| Tổng | **16** | **4** | **4** | **0** |

Ký hiệu trong bảng: O = OPTIMAL, F = FEASIBLE, T = TIMEOUT. Con số là objective.

| Map | Order repeated | Order incremental | Order binary | CP-SAT | Cận tổng hợp |
| --- | --- | --- | --- | --- | --- |
| GEOM100a | 66 O | 66 O | 66 O | 66 O | [66,66] |
| GEOM100b | 71 O | 71 O | 71 O | 71 O | [71,71] |
| GEOM110a | 69 O | 69 O | 69 O | 69 F | [69,69] |
| GEOM110b | 77 O | 77 O | 77 T | 77 F | [77,77] |
| GEOM120a | 82 O | 82 O | 82 O | 82 F | [82,82] |
| GEOM120b | 83 T | 83 T | 84 T | 83 F | [72,83] |

Cận tổng hợp lấy cận dưới mạnh nhất và nghiệm tốt nhất giữa các phương pháp.
Không đổi trạng thái TIMEOUT/FEASIBLE của một phương pháp thành OPTIMAL chỉ vì
phương pháp khác đã chứng minh optimum. Chỉ GEOM120b chưa có chứng minh tối ưu.

## Dữ liệu và lịch sử

- [Kế hoạch gốc](plan.json): 24 lượt, 6 map × 4 cấu hình, seed 47.
- [Checkpoint gốc](round-01-seed-47.jsonl): đủ 24 lượt; 14 OPTIMAL, 4 FEASIBLE,
  4 TIMEOUT và 2 NATIVE_CRASH. Kết thúc lúc 04:39 ngày 28/12/2026 (UTC+7).
- [CSV gốc theo method](round-01-seed-47-method.csv) và
  [theo instance](round-01-seed-47-instance.csv).
- [Kế hoạch khôi phục](error-retries/plan.json): hai lượt GEOM110b/Order repeated
  và incremental descending bị native access violation `0xC0000005` trên Windows.
- [Retry repeated](error-retries/retry-01.jsonl) và
  [retry incremental](error-retries/retry-02.jsonl): OPTIMAL 77, solve lần lượt
  khoảng 768,85 và 768,97 giây, MiniSat22/PySAT 1.9.dev21 trên Linux Docker.
- [Bộ kết quả cuối](error-retries/recovered-candidate.jsonl): đủ 24 lượt, thay
  hai ERROR bằng kết quả hợp lệ; giữ nguyên 22 lượt còn lại và đầy đủ recovery history.
- [CSV cuối theo method](error-retries/recovered-method.csv) và
  [theo instance](error-retries/recovered-instance.csv).
- [Biên bản xác thực và checksum](verification.json).

Hai native crash mất telemetry build/search; giá trị 0 trong dòng lỗi không
phải thời gian đo được. Người chạy đã chọn `--restart-unmeasured`: mỗi lần
khôi phục là **lần thử mới với ngân sách 3600 giây tìm kiếm**, không phải tiếp
tục chính xác ngân sách còn lại hay trạng thái bộ nhớ của worker cũ. Mọi thay
đổi OS và chính sách budget đều có metadata trong bản ghi cuối. Đánh giá runtime
cần tách hai lượt khôi phục Linux khỏi phép so sánh trên Windows.

Các file JSONL và plan lưu nguyên metadata, đường dẫn tuyệt đối và checksum
của máy chạy để truy nguyên. Checkpoint cũ cùng năm file full 90 giây không
được sửa hoặc gộp vào đợt này. Log crash gốc nằm ở
[`../diagnostics/isolated/`](../diagnostics/isolated/); nội dung cũng được giữ trong recovery history.

## Chạy lại và phục hồi

Từ gốc repo với môi trường Python đã cài SAT, CP-SAT và pytest:

```powershell
# Kiểm tra năm nguồn và xem kế hoạch mà không chạy solver
uv run --no-sync python scripts/rerun_timeouts.py --methods sat-order-repeated sat-order-incremental sat-order-incremental-binary cp-sat --dry-run

# Tạo đợt mới, chọn thư mục đầu ra chưa tồn tại
uv run --no-sync python scripts/rerun_timeouts.py --methods sat-order-repeated sat-order-incremental sat-order-incremental-binary cp-sat --output results/my-order-cpsat-3600

# Tiếp tục đúng đợt mới, giữ nguyên tham số và máy chạy
uv run --no-sync python scripts/rerun_timeouts.py --methods sat-order-repeated sat-order-incremental sat-order-incremental-binary cp-sat --output results/my-order-cpsat-3600 --resume

# Chỉ kiểm tra các ERROR trong checkpoint gốc, không chạy solver
uv run --no-sync python scripts/retry_timeout_errors.py --dry-run
```

`rerun_timeouts.py --selection per-method` chọn các cặp map/phương pháp luôn
hết giờ riêng từng cấu hình, thay cho giao của các phương pháp đã chọn.
`--historical-seeds` chạy năm đợt seed 47, 74, 47, 36, 113 và giữ hai đợt seed 47
riêng biệt. Mặc định là một đợt seed 47, 3600 giây tìm kiếm, một worker.

Các plan được lưu với đường dẫn máy gốc. Khi clone sang máy khác, chọn output
mới thay vì resume kế hoạch lưu trữ. Sau khi đợt mới hoàn tất, có thể phục hồi
ERROR bằng `retry_timeout_errors.py --input PATH --output NEW_DIR`.
Mặc định script từ chối chạy nếu không biết thời gian tìm kiếm trước crash.
`--restart-unmeasured` cho phép lần thử mới đầy đủ ngân sách; `--spent-search FILE`
nhận danh sách JSON gồm `instance_id`, `method`, `repeat`, `spent_search_s`,
`evidence` để chỉ trừ phần tìm kiếm đã đo đáng tin cậy. Không suy ra search từ wall.

Native SAT crash dùng Docker Desktop với Linux containers và image
`bcp-minisat22:1.9.dev21` từ Dockerfile đã có trong repo. Script kiểm tra Docker
và dựng image nếu thiếu. Candidate, log và lịch sử được ghi vào thư mục riêng;
checkpoint gốc không bị ghi đè. Retry cũng có `--resume`; các lần thử lỗi đã ghi
được giữ nguyên, không tự lặp vô hạn.

```powershell
uv run --no-sync python -m pytest -q tests/test_rerun_timeouts.py tests/test_retry_timeout_errors.py
```

Đợt này là khảo sát bổ sung, chưa tích hợp vào bảng/hình hoặc PDF Ver 6 của
năm đợt 90 giây. Các file log stdout của lần khởi động đã bị dừng không được
coi là transcript của đợt đo hoàn chỉnh và không được dùng làm nguồn tổng hợp.
