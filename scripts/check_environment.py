"""Inspect packages and optionally solve tiny models to check engine availability.

A successful tiny solve does not certify an unrestricted academic/commercial
license. Restricted community licenses may still reject large benchmark models.
"""

import argparse
import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from bcp_bench.environment import environment_metadata
from bcp_bench.solvers._common import cp_optimizer_executable

PROBES = {
    "cp-sat": ("ortools", """
from ortools.sat.python import cp_model
m = cp_model.CpModel()
x = m.new_int_var(1, 2, 'x')
m.minimize(x)
s = cp_model.CpSolver()
s.parameters.max_time_in_seconds = 2
s.parameters.num_search_workers = 1
assert s.solve(m) == cp_model.OPTIMAL
assert s.value(x) == 1
"""),
    "sat": ("pysat", """
from pysat.solvers import Solver
with Solver(name='cadical195', bootstrap_with=[[1]]) as s:
    assert s.solve() and 1 in s.get_model()
"""),
    "cplex-mip": ("cplex", """
from docplex.mp.model import Model
with Model() as m:
    x = m.integer_var(lb=1, ub=2, name='x')
    m.minimize(x)
    m.parameters.threads = 1
    m.parameters.timelimit = 2
    s = m.solve(log_output=False)
    assert s is not None and round(s[x]) == 1
import cplex
with cplex.Cplex() as large:
    for setter in (large.set_log_stream, large.set_error_stream, large.set_warning_stream, large.set_results_stream):
        setter(None)
    large.variables.add(types='B' * 1100)
    try:
        large.solve()
        print('MODEL_SIZE_OK: CPLEX solved a 1100-variable model')
    except cplex.exceptions.CplexError as exc:
        if '1016' not in str(exc):
            raise
        print('MODEL_SIZE_LIMIT: CPLEX Community Edition; large benchmark models need a full license')
"""),
    "gurobi-mip": ("gurobipy", """
import gurobipy as gp
with gp.Env(empty=True) as env:
    env.setParam('OutputFlag', 0)
    env.start()
    with gp.Model(env=env) as m:
        m.Params.Threads = 1
        m.Params.TimeLimit = 2
        x = m.addVar(lb=1, ub=2, vtype=gp.GRB.INTEGER)
        m.setObjective(x)
        m.optimize()
        assert m.Status == gp.GRB.OPTIMAL and round(x.X) == 1
"""),
    "cplex-cp": ("docplex", """
import os
from docplex.cp.model import CpoModel
m = CpoModel()
x = m.integer_var(min=1, max=2, name='x')
m.add(m.minimize(x))
kwargs = dict(TimeLimit=2, Workers=1, LogVerbosity='Quiet')
if os.environ.get('CPO_EXECUTABLE'):
    kwargs['execfile'] = os.environ['CPO_EXECUTABLE']
s = m.solve(**kwargs)
assert s.is_solution() and s[x] == 1
"""),
}


def check_environment(probe_licenses: bool = False) -> dict:
    report = environment_metadata()
    executable = cp_optimizer_executable()
    report["cp_optimizer_executable"] = executable
    report["license_note"] = "Tiny solves do not prove that licenses allow full benchmark sizes."
    report["engines"] = {}
    for name, (module, code) in PROBES.items():
        if importlib.util.find_spec(module) is None:
            report["engines"][name] = {"status": "MISSING_PACKAGE", "message": module}
            continue
        if not probe_licenses:
            report["engines"][name] = {"status": "NOT_PROBED", "message": "Package installed; engine/license not tested"}
            continue
        env = os.environ.copy()
        if executable:
            env["CPO_EXECUTABLE"] = executable
        try:
            result = subprocess.run([sys.executable, "-c", code], capture_output=True,
                                    text=True, encoding="utf-8", errors="replace", timeout=45, env=env)
            diagnostic = (result.stderr or result.stdout).strip()
            if result.returncode == 0:
                if "MODEL_SIZE_LIMIT:" in diagnostic:
                    status = "AVAILABLE_LIMITED"
                    diagnostic = diagnostic[diagnostic.index("MODEL_SIZE_LIMIT:"):]
                elif "MODEL_SIZE_OK:" in diagnostic:
                    status = "AVAILABLE"
                    diagnostic = diagnostic[diagnostic.index("MODEL_SIZE_OK:"):]
                else:
                    status, diagnostic = "AVAILABLE", "Tiny model solved; large-model license limits not tested"
            elif "license" in diagnostic.lower() or "licence" in diagnostic.lower():
                status = "LICENSE_ERROR"
            else:
                status = "ENGINE_ERROR"
        except subprocess.TimeoutExpired:
            status, diagnostic = "PROBE_TIMEOUT", "Engine probe exceeded 45 seconds"
        except OSError as exc:
            status, diagnostic = "ENVIRONMENT_ERROR", str(exc)
        report["engines"][name] = {"status": status, "message": diagnostic[-2000:]}
    return report


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--probe-licenses", action="store_true")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args(argv)
    report = check_environment(args.probe_licenses)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"Python: {report['python'].split()[0]} | OS: {report['os']}")
        print(f"CPU: {report['cpu']} | RAM: {report['ram_bytes'] / 1024**3:.1f} GiB")
        for package, version in report["packages"].items():
            print(f"{package}: {version or 'not installed'}")
        for engine, result in report["engines"].items():
            print(f"{engine}: {result['status']} - {result['message']}")
        print(report["license_note"])
    accepted = {"AVAILABLE"} if args.probe_licenses else {"NOT_PROBED"}
    return int(any(result["status"] not in accepted for result in report["engines"].values()))


if __name__ == "__main__":
    raise SystemExit(main())
