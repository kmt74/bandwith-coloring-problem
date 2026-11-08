"""Parser rejection, independent coloring checks and bounds against brute force."""

import itertools
import hashlib
import json
import random
from dataclasses import FrozenInstanceError
from pathlib import Path

import pytest

from bcp_bench.color_bounds import compute_bounds
from bcp_bench.solution_validator import validate_coloring
from bcp_bench.weighted_graph import WeightedGraph, load_graph

ROOT = Path(__file__).resolve().parents[1]


def graph(**changes):
    return WeightedGraph.from_dict({"id": "test", "vertices": 3,
                                    "edges": [[1, 0, 2], [1, 2, 1]], **changes})


def test_normalization_and_immutable_provenance():
    source = {"url": "example", "notes": ["original"]}
    g = graph(edges=[[1, 0, 2], [0, 1, 2]], source=source, custom={"tags": [1]})
    source["notes"].append("mutation")
    assert g.edges == ((0, 1, 2),)
    assert g.to_dict()["source"]["notes"] == ["original"]
    with pytest.raises(FrozenInstanceError):
        g.num_vertices = 5
    with pytest.raises(TypeError):
        g.source["url"] = "changed"
    with pytest.raises(TypeError):
        g.metadata["custom"]["tags"][0] = 2
    assert WeightedGraph.from_dict(g.to_dict()) == g


@pytest.mark.parametrize("changes", [
    {"id": ""}, {"id": 4}, {"vertices": -1}, {"vertices": True}, {"vertices": 3.0},
    {"edges": None}, {"edges": [[0, 1]]}, {"edges": [[0, 1, 1, 2]]},
    {"edges": [[0, 0, 1]]}, {"edges": [[0, 3, 1]]}, {"edges": [[-1, 2, 1]]},
    {"edges": [[0, 1, 0]]}, {"edges": [[0, 1, -1]]}, {"edges": [[0, 1, 1.5]]},
    {"edges": [[False, 1, 1]]}, {"edges": [[0, 1, True]]},
    {"edges": [[0, 1, "2"]]}, {"edges": [[0, 1, 2], [1, 0, 3]]},
    {"source": float("nan")},
])
def test_reject_bad_graph(changes):
    with pytest.raises(ValueError):
        graph(**changes)


@pytest.mark.parametrize("data", [[], {}, {"id": "a", "vertices": 0}])
def test_missing_fields(data):
    with pytest.raises(ValueError):
        WeightedGraph.from_dict(data)


def test_json_bom_and_duplicate_keys(tmp_path):
    path = tmp_path / "graph.json"
    path.write_text(json.dumps(graph().to_dict()), encoding="utf-8-sig")
    assert load_graph(path) == graph()
    path.write_text('{"id":"a","id":"b","vertices":0,"edges":[]}', encoding="utf-8")
    with pytest.raises(ValueError, match="Duplicate JSON key"):
        load_graph(path)


@pytest.mark.parametrize("coloring", [
    None, "123", [1, 3], [1, 3, 2, 1], [1, 2, 1], [0, 3, 1],
    [True, 3, 1], [1.0, 3, 1], {0: 1, 1: 3}, {"0": 1, 1: 3, 2: 1},
    {False: 1, 1: 3, 2: 1}, {0: 1, 1: 3, 2: 1, 3: 1},
])
def test_reject_bad_colorings(coloring):
    with pytest.raises(ValueError):
        validate_coloring(graph(), coloring)


def test_objective_uses_maximum_not_number_of_distinct_colors():
    assert validate_coloring(graph(), {0: 1, 1: 5, 2: 1}) == 5
    with pytest.raises(ValueError, match="Reported objective"):
        validate_coloring(graph(), [1, 5, 1], 2)
    assert validate_coloring(graph(vertices=0, edges=[]), {}) == 0


def test_bounds_against_exhaustive_small_graphs():
    rng = random.Random(42)
    for n in range(5):
        for _ in range(12):
            edges = [(u, v, rng.randint(1, 3)) for u in range(n) for v in range(u + 1, n)
                     if rng.random() < .5]
            g = graph(vertices=n, edges=edges)
            bounds = compute_bounds(g)
            optimum = next(k for k in range(bounds.lower_bound, bounds.upper_bound + 1)
                           if any(all(abs(colors[u] - colors[v]) >= w for u, v, w in g.edges)
                                  for colors in itertools.product(range(1, k + 1), repeat=n)))
            assert bounds.lower_bound <= optimum <= bounds.upper_bound
            assert validate_coloring(g, bounds.coloring) == bounds.upper_bound
            assert compute_bounds(g) == bounds


def test_large_weights_skip_forbidden_intervals():
    bounds = compute_bounds(graph(vertices=2, edges=[[0, 1, 10**12]]))
    assert bounds.lower_bound == bounds.upper_bound == 10**12 + 1


def test_committed_dataset_and_manifest():
    directory = ROOT / "data/benchmark"
    manifest = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
    for item in manifest:
        g = load_graph(directory / item["filename"])
        assert g.id == item["id"] and g.num_vertices == item["vertices"]
        assert len(g.edges) == item["edges"]
        assert hashlib.sha256((directory / item["filename"]).read_bytes()).hexdigest() == item["sha256"]
        bounds = compute_bounds(g)
        assert bounds.lower_bound <= bounds.upper_bound
