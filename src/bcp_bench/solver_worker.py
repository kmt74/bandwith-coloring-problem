"""Private child-process entry point for crash-isolated benchmark jobs."""

import json
from pathlib import Path
import sys
import traceback

from .benchmark import _invoke
from .weighted_graph import WeightedGraph


def main():
    for stream in (sys.stdin, sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    try:
        request = json.loads(sys.stdin.read())
        graph = WeightedGraph.from_dict(request["graph"])
        result = _invoke(request["method"], graph, **request["settings"])
        payload = result.to_dict()
    except Exception as exc:
        traceback.print_exc()
        payload = {"exception": {"type": type(exc).__name__, "message": str(exc)}}
    Path(sys.argv[1]).write_text(json.dumps(payload, ensure_ascii=False, allow_nan=False), encoding="utf-8")


if __name__ == "__main__":
    main()
