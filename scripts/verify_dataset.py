"""Validate every benchmark manifest; optionally verify GEOM against COLOR02."""

import argparse
import hashlib
import json
import sys
import tempfile
from pathlib import Path
from urllib.request import urlopen

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from bcp_bench.weighted_graph import load_graph
from bcp_bench.datasets import benchmark_directories
from convert_geom_to_json import parse_geom_col

SOURCE = "https://mat.tepper.cmu.edu/COLOR02/INSTANCES/"


def verify_directory(directory: Path, *, update=False, verify_source=False) -> int:
    manifest_path = directory / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if len({row["filename"] for row in manifest}) != len(manifest):
        raise ValueError(f"{manifest_path}: duplicate filenames in manifest")
    if {row["filename"] for row in manifest} != {p.name for p in directory.glob("*.json") if p.name != "manifest.json"}:
        raise ValueError(f"{manifest_path}: manifest does not match the dataset files")
    is_geom = directory.resolve() == (Path(__file__).resolve().parents[1] / "data/benchmark").resolve()
    for row in manifest:
        path = directory / row["filename"]
        if path.resolve().parent != directory.resolve():
            raise ValueError("Manifest filenames must stay inside the dataset directory")
        graph = load_graph(path)
        weights = [w for _, _, w in graph.edges]
        expected = {"id": graph.id, "vertices": graph.num_vertices, "edges": len(graph.edges),
                    "density": round(len(weights) / max(1, graph.num_vertices * (graph.num_vertices - 1) // 2), 4),
                    "min_weight": min(weights, default=0), "max_weight": max(weights, default=0),
                    "avg_weight": round(sum(weights) / len(weights), 2) if weights else 0,
                    "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
        for key, value in expected.items():
            required = is_geom or key in {"id", "vertices", "edges", "density"}
            if not update and (required or key in row) and row.get(key) != value:
                raise ValueError(f"{path.name}: {key} mismatch ({row.get(key)!r} != {value!r})")
        if update:
            row.update(expected)
            row.update(source_url=SOURCE + graph.id + ".col",
                       license="UNSPECIFIED: no explicit license found in source index or instance header",
                       conversion="Drop self-loops and node weights; 1-based to 0-based; normalize undirected edges",
                       conversion_script="scripts/convert_geom_to_json.py")
        if verify_source:
            url = SOURCE + graph.id + ".col"
            with urlopen(url, timeout=20) as response:
                original = response.read()
            digest = hashlib.sha256(original).hexdigest()
            with tempfile.TemporaryDirectory() as directory:
                raw_path = Path(directory) / (graph.id + ".col")
                raw_path.write_bytes(original)
                converted = parse_geom_col(str(raw_path))
                if converted["vertices"] != graph.num_vertices or converted["edges"] != [list(e) for e in graph.edges]:
                    raise ValueError(f"Original source differs from committed JSON: {graph.id}")
            if update:
                row.update(original_sha256=digest, source_verified=True)
            elif row.get("original_sha256") != digest:
                raise ValueError(f"Original checksum mismatch: {graph.id}")
        print(f"OK {graph.id}", flush=True)
    if update:
        manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
                                 encoding="utf-8", newline="\n")
    print(f"{directory.name}: verified {len(manifest)} instances")
    return len(manifest)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", default="all", help="all benchmark datasets (default), or a dataset directory")
    parser.add_argument("--update", action="store_true", help="Update GEOM JSON checksums and provenance")
    parser.add_argument("--verify-source", action="store_true", help="Download and compare original GEOM .col files")
    args = parser.parse_args(argv)
    directories = benchmark_directories() if args.data == "all" else [Path(args.data)]
    geom = Path(__file__).resolve().parents[1] / "data/benchmark"
    if (args.update or args.verify_source) and directories != [geom] and [p.resolve() for p in directories] != [geom.resolve()]:
        parser.error("--update and --verify-source require --data data/benchmark (GEOM only)")
    try:
        if not directories:
            raise ValueError("No benchmark datasets found")
        total = sum(verify_directory(path, update=args.update, verify_source=args.verify_source)
                    for path in directories)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.error(str(exc))
    print(f"Verified {total} instances")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
