# Báo cáo Bài tập lớn 2

**Đánh giá thực nghiệm các mã hóa SAT và chiến lược tìm kiếm cho bài toán tô màu băng thông**

[Đọc bản PDF Ver 6](main.pdf) · [Toàn văn LaTeX](main.tex) · [Dữ liệu thực nghiệm](../../results/README.md)

## Nội dung và định dạng

Bản báo cáo hiện tại là **Ver 6, 26 trang**, đồng bộ với bản đã chốt ngày 01/12/2026; bảng phân công được cập nhật ngày 08/12/2026. Hai mục Dữ liệu và khả năng tái lập, Đóng góp của các thành viên cùng nằm trên trang 22 ngay sau phần 8.

Báo cáo gồm tám phần: giới thiệu; phát biểu bài toán và dữ liệu; SAT; MIP; CP/CP-SAT; thiết kế thực nghiệm; kết quả và thảo luận; kết luận và hướng phát triển. Phần SAT gồm bốn mục: biểu diễn BCP bằng SAT, mã hóa, chuyển bài toán quyết định thành tối ưu hóa và các phương pháp SAT. Phụ lục lưu chứng minh, thông tin các đợt chạy và số liệu từng đồ thị.

Tài liệu dùng lớp Elsevier CAS một cột với thiết lập trong `report-format.tex`: khổ 192 × 262 mm, lề ngang 13,7 mm, lề dọc 19 mm, thân bài 10 pt và giãn dòng cơ sở 12 pt. Font văn bản là Times New Roman, có phương án thay bằng TeX Gyre Termes khi máy thiếu font; toán dùng STIX. Thay font có thể thay đổi cách xuống dòng.

Kết quả tốt nhất in đậm. Với các bảng so sánh hai phương án (Bảng 6, 8, 10, 11), không gạch chân kết quả còn lại. Các bảng so sánh từ ba phương án trở lên tiếp tục gạch chân kết quả tốt nhì theo phạm vi ghi ở từng bảng. Xếp hạng dùng số liệu chưa làm tròn và giữ đồng hạng. Hình 1 dùng TikZ, bốn hình kết quả là PDF vector. Bảng 5 căn giữa hai cột số. Bảng 7 có đường kẻ ngang phân tách ba nhóm số đỉnh. Các phần phương pháp được phép nối tiếp cùng trang để hạn chế khoảng trắng.

## Tệp chính

| Tệp/thư mục | Vai trò |
| --- | --- |
| `main.tex`, `main.pdf` | Bản thảo và PDF đã biên dịch |
| `report-format.tex` | Font, khoảng cách, bảng và chú thích |
| `refs.bib` | Tài liệu tham khảo |
| `cas-sc.cls`, `cas-common.sty`, `cas-model2-names.bst` | Lớp tài liệu và kiểu thư mục tham khảo |
| `tables/`, `figures/` | Các bảng và hình được sử dụng trong bản thảo |
| `analysis/common.py` | Đọc dữ liệu chuẩn, xác minh checksum và nghiệm |
| `analysis/analyze.py` | Tính thống kê, đếm CNF và sinh bảng kèm thứ hạng |
| `analysis/interpretation.py` | Tái tạo số liệu bổ sung dùng trong phân tích |
| `analysis/runtime_summary.py` | Cộng Wall của 2.145 bản ghi cuối |
| `analysis/figures.py` | Sinh bốn hình kết quả bằng cnsplots/Matplotlib |

Không lưu bản sao của `src/`, `data/` hoặc `results/raw/` trong thư mục báo cáo. Mọi phân tích đọc trực tiếp các thư mục đó từ gốc repo. Năm tệp đầu vào được cố định bằng ID và kiểm tra SHA-256 theo `results/diagnostics/five-experiments-audit.json`.

## Tạo lại bảng và hình

Chạy từ **gốc repository**. Cần Python 3.11 trở lên và uv; không cần license solver thương mại để tái phân tích kết quả đã lưu.

```powershell
$env:PYTHONUTF8 = "1"
uv sync --frozen --no-editable --extra sat --extra report --python 3.11
uv run --no-sync python report/paper/analysis/analyze.py
uv run --no-sync python report/paper/analysis/interpretation.py
uv run --no-sync python report/paper/analysis/runtime_summary.py
uv run --no-sync python report/paper/analysis/figures.py
```

Trên Linux/macOS dùng `export PYTHONUTF8=1` thay dòng PowerShell. Các thư viện vẽ/phân tích được cố định trong nhóm `report` của `pyproject.toml`, cùng phụ thuộc bắc cầu trong `uv.lock`. PySAT theo lock là 1.9.dev21, khớp môi trường đo đã lưu.

`analyze.py` đếm ba mã hóa trên cùng miền màu ban đầu, không chạy lại benchmark hoặc đo thời gian mới. Chất lượng và thời gian đều dùng đủ 33 đồ thị, tức 165 lượt/cấu hình. Báo cáo gộp Windows và 24 lượt khôi phục Linux với giả định ảnh hưởng môi trường không đáng kể; số đo gốc không được hiệu chỉnh. Hệ số tốc độ chỉ dùng các cặp cùng OPT. Tổng Wall chỉ cộng các bản ghi cuối, không cộng lượt đã thay thế. `analysis/verification.json`, `ranking.json` và `runtime_summary.json` lưu kết quả kiểm tra và tổng hợp.

## Biên dịch PDF

Từ gốc repo, với Tectonic trong PATH:

```powershell
Push-Location report/paper
tectonic main.tex
Pop-Location
```

Hoặc chạy lần lượt trong thư mục `report/paper`:

```text
xelatex -interaction=nonstopmode -halt-on-error main.tex
bibtex main
xelatex -interaction=nonstopmode -halt-on-error main.tex
xelatex -interaction=nonstopmode -halt-on-error main.tex
```

Trên Overleaf, tải `main.tex`, `report-format.tex`, `refs.bib`, ba tệp CAS cùng `tables/` và `figures/`; chọn **XeLaTeX** và `main.tex`. Không dùng pdfLaTeX vì thiết lập font dùng `fontspec`/`unicode-math`. Dữ liệu và script Python chỉ cần khi tái phân tích, không cần để biên dịch bảng/hình đã sinh.

Sau khi sửa nội dung hoặc sinh lại bảng/hình, biên dịch và xem toàn bộ PDF để kiểm tra ngắt trang, chú thích, bảng, tham chiếu và ký tự tiếng Việt. Chỉ commit `main.pdf` tương ứng với bản thảo hiện tại; các tệp LaTeX tạm được bỏ qua bởi `.gitignore`.
