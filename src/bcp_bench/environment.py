"""Reproducibility metadata; collecting versions never imports solver engines."""

import importlib.metadata
import importlib.util
import hashlib
import os
import platform
import subprocess
import sys
from pathlib import Path

from .solvers._common import cp_optimizer_executable

PACKAGES = ("bcp-bench", "python-sat", "ortools", "docplex", "cplex", "gurobipy", "psutil")


def environment_metadata() -> dict:
    import psutil

    versions = {}
    for name in PACKAGES:
        try:
            versions[name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            versions[name] = None
    root = Path(__file__).resolve().parents[2]
    try:
        commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=root, capture_output=True,
                                text=True, timeout=5, check=True).stdout.strip()
        dirty = bool(subprocess.run(["git", "status", "--porcelain"], cwd=root,
                                   capture_output=True, text=True, timeout=5, check=True).stdout)
    except (OSError, subprocess.SubprocessError):
        commit, dirty = None, None
    runtimes = {}
    cplex_spec = importlib.util.find_spec("cplex")
    if cplex_spec and cplex_spec.origin:
        internal = Path(cplex_spec.origin).parent / "_internal"
        binaries = [p for p in internal.glob("*cplex*") if p.suffix.lower() in (".dll", ".so", ".dylib")]
        runtimes["cplex"] = [{"path": str(p), "sha256": hashlib.sha256(p.read_bytes()).hexdigest()}
                             for p in sorted(binaries)]
    optimizer = cp_optimizer_executable()
    if optimizer and Path(optimizer).is_file():
        runtimes["cp_optimizer"] = {"path": optimizer,
                                     "sha256": hashlib.sha256(Path(optimizer).read_bytes()).hexdigest()}
    return {"python": sys.version, "executable": sys.executable, "os": platform.platform(),
            "cpu": platform.processor() or os.environ.get("PROCESSOR_IDENTIFIER"),
            "logical_cpus": psutil.cpu_count(), "physical_cpus": psutil.cpu_count(logical=False),
            "ram_bytes": psutil.virtual_memory().total, "packages": versions,
            "git_commit": commit, "git_dirty": dirty, "native_runtimes": runtimes}
