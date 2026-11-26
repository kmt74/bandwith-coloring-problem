# Báo cáo BTL2 (LaTeX, Elsevier cas-sc)

Bài báo khoa học cho bài tập lớn số 2, viết bằng template `cas-sc` theo yêu cầu môn học.

## Cấu trúc

| Đường dẫn | Nội dung |
| --- | --- |
| `main.tex` | Toàn văn báo cáo (tiếng Việt) |
| `refs.bib` | Tài liệu tham khảo |
| `cas-sc.cls`, `cas-common.sty`, `model1-num-names.bst` | Template Elsevier CAS single column |
| `tables/*.tex` | Bảng sinh tự động từ dữ liệu thô |
| `figures/*.pdf` | Hình vẽ bằng cnsplots (kèm bản `.png` để xem nhanh) |
| `data/*.csv`, `data/key_numbers.json` | Dữ liệu trung gian: bảng gọn mỗi lượt, kích thước CNF, so sánh theo cặp |
| `analysis/analyze.py` | Đọc mọi file `results/raw/coursework-*-full.jsonl` (hiện có 5 đợt), tự suy ra tập runtime (bỏ đồ thị có lượt chạy lại trên Linux), tính U, L, Gap, so sánh theo cặp, xuất bảng |
| `analysis/figures.py` | Vẽ 6 hình bằng cnsplots từ `data/*.csv` |

## Tạo lại bảng và hình

Chạy từ thư mục gốc của repository:

```bash
python -m pip install pandas numpy cnsplots
python report/paper/analysis/analyze.py
python report/paper/analysis/figures.py
```

`analyze.py` cũng dựng lại ba encoding ở cùng miền `K = U0` để đếm số biến và clause. Bước này chỉ đếm, không giải và không đo thời gian, nên chạy trên máy nào cũng được.

## Biên dịch PDF

Trên Overleaf: tải cả thư mục `report/paper` lên (bỏ qua `analysis/`, `data/` và các file `.png` nếu muốn), chọn compiler **pdfLaTeX**, file chính `main.tex`.

Trên máy có TeX Live hoặc MiKTeX:

```bash
pdflatex main && bibtex main && pdflatex main && pdflatex main
```

Báo cáo dùng tiếng Việt với bảng mã T5 (gói `vntex`, có sẵn trong TeX Live đầy đủ và trên Overleaf) và font TeX Gyre Termes/Heros.

## Việc còn phải điền trước khi nộp

Các chỗ đánh dấu bằng chữ đỏ hoặc ngoặc vuông trong `main.tex`:

- Mã sinh viên của Nguyễn Ngọc Thắng (dòng `\cortext` trong `main.tex`).
- Tên khoa/trường (đang ghi tạm: Khoa CNTT, Trường Đại học Công nghệ, ĐHQGHN).
- Tên thương mại của CPU máy chạy benchmark (metadata chỉ ghi `Intel64 Family 6 Model 186`).
