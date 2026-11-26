"""Install locked dependencies and connect an existing licensed CPLEX Studio."""

import argparse
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(__file__).resolve().parents[1]


def studio_candidates():
    paths = [Path(value) for name, value in sorted(os.environ.items(), reverse=True)
             if re.fullmatch(r"CPLEX_STUDIO_DIR\d*", name)]
    for parent in (Path("C:/Program Files/IBM/ILOG"), Path("C:/Program Files (x86)/IBM/ILOG"),
                   Path("/opt/ibm/ILOG")):
        paths.extend(sorted(parent.glob("CPLEX_Studio*"), reverse=True))
    return list(dict.fromkeys(p.resolve() for p in paths if p.is_dir()))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--studio", type=Path, help="Existing CPLEX Studio installation to use")
    parser.add_argument("--no-sync", action="store_true", help="Use dependencies already installed in .venv")
    args = parser.parse_args(argv)
    bin_dir = ROOT / ".venv" / ("Scripts" if os.name == "nt" else "bin")
    interpreter = bin_dir / ("python.exe" if os.name == "nt" else "python")
    if not args.no_sync:
        uv = shutil.which("uv")
        if not uv:
            parser.error("uv is not installed or is not on PATH")
        # A regular wheel avoids setuptools' locale-dependent editable .pth
        # encoding on Windows when the checkout path contains Vietnamese text.
        result = subprocess.run([uv, "sync", "--all-extras", "--frozen",
                                 "--no-editable", "--python", "3.11"], cwd=ROOT)
        if result.returncode:
            return result.returncode
    if not interpreter.is_file():
        parser.error("Missing .venv interpreter; rerun without --no-sync")
    candidates = [args.studio.resolve()] if args.studio else studio_candidates()
    if candidates:
        studio = candidates[0]
        if not (studio / "cplex").is_dir() or not (studio / "cpoptimizer").is_dir():
            parser.error(f"Not a CPLEX Optimization Studio installation: {studio}")
        docplex = bin_dir / ("docplex.exe" if os.name == "nt" else "docplex")
        print(f"Connecting installed CPLEX Studio: {studio}", flush=True)
        upgraded = subprocess.run([str(docplex), "config", "--upgrade", str(studio)], cwd=ROOT)
        if upgraded.returncode:
            return upgraded.returncode
    else:
        print("No installed CPLEX Studio found; probing installed runtimes for capacity.", flush=True)
    return subprocess.run([str(interpreter), str(ROOT / "scripts/check_environment.py"),
                           "--probe-licenses"], cwd=ROOT).returncode


if __name__ == "__main__":
    raise SystemExit(main())
