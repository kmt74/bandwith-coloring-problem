"""Full audits must accept a new uniform experiment seed and reject mixing seeds."""

import importlib.util
import json
from pathlib import Path

import pytest


def test_full_audit_infers_seed_74_and_rejects_mixed_or_forced_wrong_seed(tmp_path, monkeypatch):
    root = Path(__file__).resolve().parents[1]
    monkeypatch.syspath_prepend(str(root / "scripts"))
    spec = importlib.util.spec_from_file_location("audit_settings_test", root / "scripts/check_full_results.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    # A settings-only fixture: use validated colorings, strip prior attempt
    # provenance, and write only to pytest's temporary directory.
    source = root / "results/raw/coursework-5a3319bb699b-full.jsonl"
    rows = [json.loads(s) for s in source.read_text(encoding="utf-8").splitlines()]
    for row in rows:
        row["seed"] = 74
        for key in list(row):
            if key.startswith("recovery_"):
                row.pop(key)
    fixture = tmp_path / "uniform.jsonl"

    def save():
        fixture.write_text("".join(json.dumps(r)+"\n" for r in rows), encoding="utf-8")

    save()
    assert len(module.check(fixture)) == 429
    with pytest.raises(ValueError, match="Unexpected seed"):
        module.check(fixture, seed=47)
    rows[-1]["seed"] = 47
    save()
    with pytest.raises(ValueError, match="Unexpected seed"):
        module.check(fixture)
