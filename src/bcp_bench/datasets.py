"""Shared discovery of benchmark datasets and explicit instance selections."""

from pathlib import Path


DATA_ROOT = Path(__file__).resolve().parents[2] / "data"


def benchmark_directories() -> list[Path]:
    """Include every benchmark* collection, while keeping examples opt-in."""
    return sorted(path for path in DATA_ROOT.glob("benchmark*") if path.is_dir())


def discover_instances(data: str | Path = "all") -> list[Path]:
    """Accept all benchmark collections, a JSON instance, or a recursive directory."""
    if str(data) == "all":
        paths = sorted(path for directory in benchmark_directories()
                       for path in directory.rglob("*.json") if path.name != "manifest.json")
    else:
        path = Path(data)
        if path.is_file():
            paths = [path] if path.suffix == ".json" and path.name != "manifest.json" else []
        elif path.is_dir():
            paths = sorted(p for p in path.rglob("*.json") if p.name != "manifest.json")
        else:
            raise ValueError(f"Data path does not exist: {path}")
    if not paths:
        raise ValueError(f"No JSON instances in {data}")
    return paths
