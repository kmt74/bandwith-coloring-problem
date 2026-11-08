"""Immutable, validated JSON instances for undirected bandwidth coloring."""

from __future__ import annotations

import json
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path
from types import MappingProxyType
from typing import Any


def _freeze(value: Any) -> Any:
    if isinstance(value, Mapping):
        return MappingProxyType({key: _freeze(item) for key, item in value.items()})
    if isinstance(value, (list, tuple)):
        return tuple(_freeze(item) for item in value)
    return value


def _thaw(value: Any) -> Any:
    if isinstance(value, Mapping):
        return {key: _thaw(item) for key, item in value.items()}
    if isinstance(value, tuple):
        return [_thaw(item) for item in value]
    return value


@dataclass(frozen=True)
class WeightedGraph:
    id: str
    num_vertices: int
    edges: tuple[tuple[int, int, int], ...]
    source: Any = None
    metadata: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not isinstance(self.id, str) or not self.id.strip():
            raise ValueError("id must be a nonempty string")
        if type(self.num_vertices) is not int or self.num_vertices < 0:
            raise ValueError("vertices must be a nonnegative integer")
        if not isinstance(self.edges, (list, tuple)):
            raise ValueError("edges must be an array")
        merged: dict[tuple[int, int], int] = {}
        for edge in self.edges:
            if not isinstance(edge, (list, tuple)) or len(edge) != 3:
                raise ValueError(f"Expected [u, v, weight], got {edge!r}")
            u, v, weight = edge
            if any(type(item) is not int for item in edge):
                raise ValueError(f"Edge values must be integers: {edge!r}")
            if not (0 <= u < self.num_vertices and 0 <= v < self.num_vertices):
                raise ValueError(f"Vertex outside 0..{self.num_vertices - 1}: {edge!r}")
            if u == v or weight < 1:
                raise ValueError(f"Self-loops and nonpositive weights are invalid: {edge!r}")
            key = (min(u, v), max(u, v))
            if key in merged and merged[key] != weight:
                raise ValueError(f"Conflicting duplicate edge {key}: {merged[key]} and {weight}")
            merged[key] = weight
        if not isinstance(self.metadata, Mapping):
            raise ValueError("metadata must be an object")
        if {"id", "vertices", "edges", "source"} & self.metadata.keys():
            raise ValueError("metadata must not override graph fields")
        try:
            provenance = json.loads(json.dumps(
                {"source": _thaw(self.source), "metadata": _thaw(self.metadata)}, allow_nan=False
            ))
        except (TypeError, ValueError) as exc:
            raise ValueError("Provenance must contain finite JSON values") from exc
        object.__setattr__(self, "edges", tuple((u, v, w) for (u, v), w in sorted(merged.items())))
        object.__setattr__(self, "source", _freeze(provenance["source"]))
        object.__setattr__(self, "metadata", _freeze(provenance["metadata"]))

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> WeightedGraph:
        if not isinstance(data, Mapping):
            raise ValueError("Graph JSON must be an object")
        missing = {"id", "vertices", "edges"} - data.keys()
        if missing:
            raise ValueError(f"Missing graph fields: {sorted(missing)}")
        return cls(data["id"], data["vertices"], data["edges"], data.get("source"),
                   {key: value for key, value in data.items()
                    if key not in {"id", "vertices", "edges", "source"}})

    def to_dict(self) -> dict[str, Any]:
        return {"id": self.id, "vertices": self.num_vertices,
                "edges": [list(edge) for edge in self.edges], "source": _thaw(self.source),
                **_thaw(self.metadata)}


def load_graph(path: str | Path) -> WeightedGraph:
    """Read UTF-8 (including BOM); reject duplicate keys instead of overwriting."""
    def unique_keys(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError(f"Duplicate JSON key: {key}")
            result[key] = value
        return result

    with Path(path).open(encoding="utf-8-sig") as stream:
        return WeightedGraph.from_dict(json.load(stream, object_pairs_hook=unique_keys))
