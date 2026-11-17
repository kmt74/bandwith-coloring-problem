"""Generate controlled synthetic Erdős–Rényi random graphs for BCP benchmark.

Parameters design based on project proposal:
- Number of vertices n: 100, 200, 400
- Edge probability p: 0.1 (sparse), 0.3 (medium), 0.5 (dense)
- Edge weight ranges: [1, 9] (narrow) and [1, 30] (broad)
- Seeds: 3 seeds per combination (42, 43, 44)
Total instances: 3 * 3 * 2 * 3 = 54
"""

import json
import random
from pathlib import Path
from typing import List, Tuple


def generate_er_bcp(
    n: int,
    p: float,
    weight_max: int,
    seed: int
) -> dict:
    """Generate a single reproducible Erdős–Rényi graph with integer weights."""
    rng = random.Random(seed)
    edges: List[List[int]] = []

    for u in range(n):
        for v in range(u + 1, n):
            if rng.random() < p:
                weight = rng.randint(1, weight_max)
                edges.append([u, v, weight])

    instance_id = f"ER_n{n}_p{p:.1f}_w{weight_max}_s{seed}"

    return {
        "id": instance_id,
        "vertices": n,
        "edges": edges,
        "source": f"Synthetic Erdős-Rényi G(n={n}, p={p}, w=[1, {weight_max}], seed={seed})",
        "metadata": {
            "family": "synthetic_erdos_renyi",
            "n": n,
            "p": p,
            "weight_max": weight_max,
            "seed": seed,
            "edge_count": len(edges),
            "density": round(len(edges) / ((n * (n - 1)) / 2), 4) if n > 1 else 0.0
        }
    }


def generate_all_54_instances(out_dir: Path) -> List[dict]:
    out_dir.mkdir(parents=True, exist_ok=True)
    vertex_sizes = [100, 200, 400]
    probabilities = [0.1, 0.3, 0.5]
    weight_ranges = [9, 30]
    seeds = [42, 43, 44]

    manifest = []
    print(f"Generating 54 Erdős–Rényi BCP instances in {out_dir}...")

    count = 0
    for n in vertex_sizes:
        for p in probabilities:
            for w_max in weight_ranges:
                for s in seeds:
                    count += 1
                    data = generate_er_bcp(n=n, p=p, weight_max=w_max, seed=s)
                    file_path = out_dir / f"{data['id']}.json"
                    with open(file_path, "w", encoding="utf-8") as f:
                        json.dump(data, f, indent=2)

                    manifest.append({
                        "id": data["id"],
                        "filename": file_path.name,
                        "family": "synthetic_erdos_renyi",
                        "vertices": data["vertices"],
                        "edges": len(data["edges"]),
                        "density": data["metadata"]["density"],
                        "weight_max": w_max,
                        "seed": s
                    })
                    print(f"[{count:02d}/54] {data['id']}: {data['vertices']} vertices, {len(data['edges'])} edges")

    manifest_path = out_dir / "manifest.json"
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)

    print(f"\nĐã lưu manifest.json cho 54 đồ thị ngẫu nhiên tại: {manifest_path}")
    return manifest


if __name__ == "__main__":
    repo_root = Path(__file__).resolve().parent.parent
    target_dir = repo_root / "data" / "benchmark_random"
    generate_all_54_instances(target_dir)
