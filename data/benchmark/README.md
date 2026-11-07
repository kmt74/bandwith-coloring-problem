# Benchmark instances (COLOR02 - GEOM)

Bộ dữ liệu thực nghiệm gồm 33 đồ thị BCP thuộc họ **GEOM** từ cuộc thi benchmark quốc tế **COLOR02** (Computational Symposium on Graph Coloring and its Generalizations, do Michael Trick tổ chức tại Đại học Carnegie Mellon).

- **Nguồn gốc (Provenance)**: `https://mat.tepper.cmu.edu/COLOR02/INSTANCES/`
- **Tập tin gốc**: `datasetBCP/dataset_geom/*.col`
- **Script chuyển đổi**: [scripts/convert_geom_to_json.py](file:///d:/ki1n3/khmt/bandwith-coloring-problem/scripts/convert_geom_to_json.py)
- **Tập tin manifest**: [data/benchmark/manifest.json](file:///d:/ki1n3/khmt/bandwith-coloring-problem/data/benchmark/manifest.json)

### Quy chuẩn chuyển đổi:
1. Lọc bỏ các cạnh tự khuyên (`e u u d`) và các dòng trọng số đỉnh `n` vốn chỉ dùng cho bài toán Multi-coloring.
2. Chuẩn hóa chỉ số đỉnh từ 1-indexed (DIMACS) sang 0-indexed (chuẩn JSON của dự án).
3. Đảm bảo cạnh vô hướng $u < v$ và không trùng lặp.
4. Kích thước đồ thị: từ 20 đến 120 đỉnh, chia làm 3 phân nhóm mật độ:
   - Thưa (`GEOMn`): mật độ $\approx 10\%-11\%$
   - Trung bình (`GEOMna`): mật độ $\approx 18\%-20\%$
   - Dày (`GEOMnb`): mật độ $\approx 17\%-21\%$
