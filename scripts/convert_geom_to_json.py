"""Script to convert COLOR02 GEOM .col instances to standardized BCP JSON format."""

import glob
import hashlib
import json
import os
import sys
from pathlib import Path

# Ensure UTF-8 output on Windows console
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def parse_geom_col(filepath: str) -> dict:
    instance_id = Path(filepath).stem
    num_vertices = 0
    edge_dict = {}  # (u, v) -> weight

    with open(filepath, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("c"):
                continue

            parts = line.split()
            tag = parts[0].lower()

            if tag == "p":
                # p band <vertices> <edges> or p edge <vertices> <edges>
                if len(parts) >= 3:
                    num_vertices = int(parts[2])

            elif tag == "e":
                # e <u> <v> [weight]
                if len(parts) < 3:
                    continue
                u = int(parts[1]) - 1  # convert 1-indexed to 0-indexed
                v = int(parts[2]) - 1

                # Ignore self-loops (used only for multicoloring)
                if u == v:
                    continue

                weight = int(parts[3]) if len(parts) >= 4 else 1

                # Normalize undirected edge (u < v)
                u_norm, v_norm = min(u, v), max(u, v)

                if (u_norm, v_norm) in edge_dict:
                    existing_weight = edge_dict[(u_norm, v_norm)]
                    if existing_weight != weight:
                        print(
                            f"Warning [{instance_id}]: duplicate edge ({u_norm}, {v_norm}) "
                            f"conflicting weights: {existing_weight} vs {weight}. Keeping max."
                        )
                        edge_dict[(u_norm, v_norm)] = max(existing_weight, weight)
                else:
                    edge_dict[(u_norm, v_norm)] = weight

            elif tag == "n":
                # Multi-coloring node weight, ignore for standard BCP
                continue

    # Sort edges for determinism
    sorted_edges = [
        [u, v, w] for (u, v), w in sorted(edge_dict.items(), key=lambda x: (x[0][0], x[0][1]))
    ]

    return {
        "id": instance_id,
        "vertices": num_vertices,
        "edges": sorted_edges,
        "source": f"COLOR02 GEOM benchmark ({Path(filepath).name})",
    }


def main():
    repo_root = Path(__file__).resolve().parent.parent
    src_dir = repo_root / "datasetBCP" / "dataset_geom"
    out_dir = repo_root / "data" / "benchmark"
    out_dir.mkdir(parents=True, exist_ok=True)

    col_files = sorted(glob.glob(str(src_dir / "*.col")))
    if not col_files:
        print(f"Không tìm thấy file .col trong {src_dir}")
        return

    manifest = []
    print(f"Bắt đầu chuyển đổi {len(col_files)} file .col sang JSON chuẩn...")

    for col_path in col_files:
        data = parse_geom_col(col_path)
        out_path = out_dir / f"{data['id']}.json"

        with open(out_path, "w", encoding="utf-8", newline="\n") as f:
            json.dump(data, f, indent=2)

        v_count = data["vertices"]
        e_count = len(data["edges"])
        weights = [e[2] for e in data["edges"]] if data["edges"] else [0]
        max_possible_edges = (v_count * (v_count - 1)) // 2 if v_count > 1 else 1
        density = round(e_count / max_possible_edges, 4)

        manifest.append(
            {
                "id": data["id"],
                "filename": out_path.name,
                "vertices": v_count,
                "edges": e_count,
                "density": density,
                "min_weight": min(weights),
                "max_weight": max(weights),
                "avg_weight": round(sum(weights) / len(weights), 2) if weights else 0,
                "sha256": hashlib.sha256(out_path.read_bytes()).hexdigest(),
                "source_url": f"https://mat.tepper.cmu.edu/COLOR02/INSTANCES/{data['id']}.col",
                "original_sha256": hashlib.sha256(Path(col_path).read_bytes()).hexdigest(),
                "source_verified": False,
                "license": "UNSPECIFIED: no explicit license found in source index or instance header",
                "conversion": "Drop self-loops and node weights; 1-based to 0-based; normalize undirected edges",
                "conversion_script": "scripts/convert_geom_to_json.py",
            }
        )
        print(f"  -> {data['id']}: {v_count} đỉnh, {e_count} cạnh (mật độ {density})")

    manifest_path = out_dir / "manifest.json"
    with open(manifest_path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(manifest, f, indent=2)

    print(f"\nChuyển đổi hoàn tất! {len(col_files)} file JSON và manifest.json đã lưu tại: {out_dir}")


if __name__ == "__main__":
    main()
