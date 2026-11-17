"""Batch downloader and converter for all 20 MS-CAP / BMCP instances (c21, c25, c55)
from https://github.com/bcp-ese/bcp-ese/tree/main/dataset into standard BCP JSON format.
"""

import json
import sys
import urllib.request
from pathlib import Path
from typing import Dict, List, Tuple

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

MSCAP_FILES = [
    # 16 c21 instances
    "c21_1_d1.col", "c21_1_d2.col",
    "c21_2_d1.col", "c21_2_d2.col",
    "c21_3_d1.col", "c21_3_d2.col",
    "c21_4_d1.col", "c21_4_d2.col",
    "c21_5_d1.col", "c21_5_d2.col",
    "c21_6_d1.col", "c21_6_d2.col",
    "c21_7_d1.col", "c21_7_d2.col",
    "c21_8_d1.col", "c21_8_d2.col",
    # 2 c25 instances
    "c25_1_d3.col", "c25_1_d4.col",
    # 2 c55 instances
    "c55_1_d1.col", "c55_2_d2.col",
]

RAW_BASE_URL = "https://raw.githubusercontent.com/bcp-ese/bcp-ese/main/dataset/"


def parse_mscap_col(content: str) -> Tuple[int, Dict[int, int], Dict[int, int], Dict[Tuple[int, int], int]]:
    demands: Dict[int, int] = {}
    internal_dists: Dict[int, int] = {}
    edge_dists: Dict[Tuple[int, int], int] = {}
    num_orig_nodes = 0

    for line in content.strip().splitlines():
        line = line.strip()
        if not line or line.startswith("c"):
            continue

        parts = line.split()
        tag = parts[0].lower()

        if tag == "p":
            if len(parts) >= 3:
                num_orig_nodes = int(parts[2])
        elif tag == "n":
            u = int(parts[1])
            demands[u] = int(parts[2])
        elif tag == "e":
            u, v, d = int(parts[1]), int(parts[2]), int(parts[3])
            if u == v:
                internal_dists[u] = d
            else:
                edge_dists[(min(u, v), max(u, v))] = d

    for u in range(1, num_orig_nodes + 1):
        if u not in demands:
            demands[u] = 1
        if u not in internal_dists:
            internal_dists[u] = 1

    return num_orig_nodes, demands, internal_dists, edge_dists


def convert_mscap_to_bcp(
    instance_id: str,
    num_orig_nodes: int,
    demands: Dict[int, int],
    internal_dists: Dict[int, int],
    edge_dists: Dict[Tuple[int, int], int],
    source_url: str = ""
) -> Tuple[dict, Dict[int, int]]:
    node_mapping: Dict[int, int] = {}
    node_copies: Dict[int, List[int]] = {}
    current_idx = 0

    for u in sorted(demands.keys()):
        k = demands[u]
        node_copies[u] = []
        for _ in range(k):
            node_copies[u].append(current_idx)
            node_mapping[current_idx] = u
            current_idx += 1

    num_vertices = current_idx
    bcp_edges: List[List[int]] = []

    # Internal clique edges
    for u, copies in node_copies.items():
        w_internal = internal_dists.get(u, 1)
        for i in range(len(copies)):
            for j in range(i + 1, len(copies)):
                v1, v2 = copies[i], copies[j]
                bcp_edges.append([min(v1, v2), max(v1, v2), w_internal])

    # Cross edges
    for (u, v), w in edge_dists.items():
        if u not in node_copies or v not in node_copies:
            continue
        for u_copy in node_copies[u]:
            for v_copy in node_copies[v]:
                bcp_edges.append([min(u_copy, v_copy), max(u_copy, v_copy), w])

    bcp_edges.sort(key=lambda x: (x[0], x[1]))

    bcp_data = {
        "id": instance_id,
        "vertices": num_vertices,
        "edges": bcp_edges,
        "source": f"MS-CAP/BMCP real-world instance ({instance_id})",
        "source_url": source_url,
        "metadata": {
            "family": "real_world_mscap",
            "original_stations": num_orig_nodes,
            "total_demand_vertices": num_vertices,
            "total_edges": len(bcp_edges),
            "density": round(len(bcp_edges) / ((num_vertices * (num_vertices - 1)) / 2), 4) if num_vertices > 1 else 0.0
        }
    }

    return bcp_data, node_mapping


def process_all_20_instances(out_dir: Path) -> List[dict]:
    out_dir.mkdir(parents=True, exist_ok=True)
    manifest = []
    total = len(MSCAP_FILES)

    print(f"Bắt đầu tải và chuyển đổi {total} đồ thị thực tế MS-CAP vào {out_dir}...")

    for idx, filename in enumerate(MSCAP_FILES, start=1):
        instance_id = Path(filename).stem
        url = RAW_BASE_URL + filename
        print(f"[{idx:02d}/{total}] Đang tải và chuyển đổi {filename}...")

        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req) as resp:
                content = resp.read().decode("utf-8")

            num_orig, demands, internal_dists, edge_dists = parse_mscap_col(content)
            bcp_data, mapping = convert_mscap_to_bcp(
                instance_id=instance_id,
                num_orig_nodes=num_orig,
                demands=demands,
                internal_dists=internal_dists,
                edge_dists=edge_dists,
                source_url=url
            )

            out_file = out_dir / f"{instance_id}.json"
            with open(out_file, "w", encoding="utf-8") as f:
                json.dump(bcp_data, f, indent=2)

            manifest.append({
                "id": instance_id,
                "filename": out_file.name,
                "family": "real_world_mscap",
                "original_stations": num_orig,
                "vertices": bcp_data["vertices"],
                "edges": len(bcp_data["edges"]),
                "density": bcp_data["metadata"]["density"],
                "source_url": url
            })

            print(f"    -> Xong {instance_id}: {bcp_data['vertices']} đỉnh, {len(bcp_data['edges'])} cạnh")

        except Exception as e:
            print(f"    [!] Lỗi khi xử lý {filename}: {e}")

    manifest_file = out_dir / "manifest.json"
    with open(manifest_file, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)

    print(f"\nHoàn tất 100%! Đã lưu {len(manifest)} đồ thị thực tế tại: {out_dir}")
    return manifest


if __name__ == "__main__":
    repo_root = Path(__file__).resolve().parent.parent
    target_dir = repo_root / "data" / "benchmark_real"
    process_all_20_instances(target_dir)
