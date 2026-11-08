"""Check GEOM statistics/checksums; optionally compare with original COLOR02 files."""

import argparse
import hashlib
import json
import sys
import tempfile
from pathlib import Path
from urllib.request import urlopen

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from bcp_bench.weighted_graph import load_graph
from convert_geom_to_json import parse_geom_col

SOURCE = "https://mat.tepper.cmu.edu/COLOR02/INSTANCES/"


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=Path(__file__).resolve().parents[1] / "data/benchmark")
    parser.add_argument("--update", action="store_true", help="Update JSON checksums and provenance")
    parser.add_argument("--verify-source", action="store_true", help="Download and compare original .col files")
    args = parser.parse_args(argv)
    manifest_path = args.data / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if len({row["filename"] for row in manifest}) != len(manifest):
        parser.error("Duplicate filenames in manifest")
    if {row["filename"] for row in manifest} != {p.name for p in args.data.glob("*.json") if p.name != "manifest.json"}:
        parser.error("Manifest does not match the dataset files")
    for row in manifest:
        path = args.data / row["filename"]
        if path.resolve().parent != args.data.resolve():
            parser.error("Manifest filenames must stay inside the dataset directory")
        graph = load_graph(path)
        weights = [w for _, _, w in graph.edges]
        expected = {"id": graph.id, "vertices": graph.num_vertices, "edges": len(graph.edges),
                    "density": round(len(weights) / max(1, graph.num_vertices * (graph.num_vertices - 1) // 2), 4),
                    "min_weight": min(weights, default=0), "max_weight": max(weights, default=0),
                    "avg_weight": round(sum(weights) / len(weights), 2) if weights else 0,
                    "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
        for key, value in expected.items():
            if not args.update and row.get(key) != value:
                parser.error(f"{path.name}: {key} mismatch ({row.get(key)!r} != {value!r})")
        if args.update:
            row.update(expected)
            row.update(source_url=SOURCE + graph.id + ".col",
                       license="UNSPECIFIED: no explicit license found in source index or instance header",
                       conversion="Drop self-loops and node weights; 1-based to 0-based; normalize undirected edges",
                       conversion_script="scripts/convert_geom_to_json.py")
        if args.verify_source:
            url = SOURCE + graph.id + ".col"
            with urlopen(url, timeout=20) as response:
                original = response.read()
            digest = hashlib.sha256(original).hexdigest()
            with tempfile.TemporaryDirectory() as directory:
                raw_path = Path(directory) / (graph.id + ".col")
                raw_path.write_bytes(original)
                converted = parse_geom_col(str(raw_path))
                if converted["vertices"] != graph.num_vertices or converted["edges"] != [list(e) for e in graph.edges]:
                    parser.error(f"Original source differs from committed JSON: {graph.id}")
            if args.update:
                row.update(original_sha256=digest, source_verified=True)
            elif row.get("original_sha256") != digest:
                parser.error(f"Original checksum mismatch: {graph.id}")
        print(f"OK {graph.id}", flush=True)
    if args.update:
        manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
                                 encoding="utf-8", newline="\n")
    print(f"Verified {len(manifest)} instances")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
