"""Run a solver in a fresh process, preserving native crash diagnostics."""

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import uuid

from .solvers.result_types import SolverResult


class IsolatedSolverError(RuntimeError):
    def __init__(self, returncode, log_path):
        self.returncode = returncode
        self.log_path = str(log_path)
        native = returncode < 0 or returncode >= 0x80000000
        self.error_kind = "NATIVE_CRASH" if native else "WORKER_FAILURE"
        super().__init__(f"Solver process exited with code {returncode} "
                         f"(0x{returncode & 0xffffffff:08X}); diagnostic log: {log_path}")


def invoke_isolated(method, graph, *, diagnostics_dir, **settings):
    """No process timeout: only the adapter's search budget limits solving.

    Use a result file rather than stdout because native engines may print logs.
    A native crash is raised to the benchmark boundary for an honest ERROR row.
    """
    diagnostics = Path(diagnostics_dir)
    diagnostics.mkdir(parents=True, exist_ok=True)
    log_path = diagnostics / f"{method}-{uuid.uuid4().hex[:12]}.log"
    environment = os.environ.copy()
    source = str(Path(__file__).resolve().parents[1])
    environment["PYTHONPATH"] = source + os.pathsep + environment.get("PYTHONPATH", "")
    request = json.dumps({"method": method, "graph": graph.to_dict(), "settings": settings},
                         ensure_ascii=False, allow_nan=False)
    with tempfile.TemporaryDirectory(prefix="bcp-solver-") as directory:
        result_path = Path(directory) / "result.json"
        command = [sys.executable, "-X", "faulthandler", "-m", "bcp_bench.solver_worker", str(result_path)]
        with log_path.open("w", encoding="utf-8") as log:
            process = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=log, stderr=log,
                                       text=True, encoding="utf-8", env=environment,
                                       creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0)
            try:
                process.communicate(request)
            except BaseException:
                import psutil

                try:
                    children = psutil.Process(process.pid).children(recursive=True)
                except psutil.Error:
                    children = []
                for child in reversed(children):
                    try:
                        child.kill()
                    except psutil.Error:
                        pass
                if process.poll() is None:
                    process.kill()
                process.wait()
                raise
        if process.returncode:
            raise IsolatedSolverError(process.returncode, log_path)
        if not result_path.is_file():
            raise RuntimeError(f"Solver process produced no result; diagnostic log: {log_path}")
        payload = json.loads(result_path.read_text(encoding="utf-8"))
        if "exception" in payload:
            error = payload["exception"]
            kinds = {"NotImplementedError": NotImplementedError, "ImportError": ImportError,
                     "ModuleNotFoundError": ModuleNotFoundError, "ValueError": ValueError, "TypeError": TypeError}
            raise kinds.get(error["type"], RuntimeError)(f"{error['type']}: {error['message']}; log: {log_path}")
        if payload.get("coloring") is not None:
            payload["coloring"] = {int(vertex): color for vertex, color in payload["coloring"].items()}
        result = SolverResult(**payload)
    if not log_path.stat().st_size:
        log_path.unlink()
    return result
