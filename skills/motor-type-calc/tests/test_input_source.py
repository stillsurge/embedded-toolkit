# -*- coding: utf-8 -*-
"""A7 输入契约测试：默认兼容裸数字，严格档拒绝无来源裸值。"""
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(ROOT, "scripts", "motor_types.py")
SPEC = os.path.join(ROOT, "examples", "motor_type_inputs_step.json")


def run(*args):
    r = subprocess.run([sys.executable, SCRIPT] + list(args), cwd=ROOT,
                       capture_output=True, text=True, encoding="utf-8",
                       errors="replace", timeout=30)
    return r.returncode, (r.stdout or "") + (r.stderr or "")


def test_default_unchanged():
    rc, out = run("--calc", "step-angle")
    assert rc == 0 and json.loads(out), out


def test_strict_rejects_bare_number():
    rc, out = run("--calc", "step-angle", "--strict-input", "--rotor-teeth", "50")
    assert rc == 2 and "E_INPUT_SOURCE" in out


def test_strict_spec_ok():
    rc, out = run("--calc", "step-angle", "--strict-input", "--input-spec", SPEC)
    assert rc == 0, out
    d = json.loads(out)
    assert d["inputsWithSource"]["rotor_teeth"]["source"]


def test_bare_value_in_spec_rejected(tmp_path):
    p = tmp_path / "s.json"
    p.write_text(json.dumps({"rotor_teeth": 50}), encoding="utf-8")
    rc, _ = run("--calc", "step-angle", "--input-spec", str(p))
    assert rc == 2


def test_strict_rejects_same_name_bare_override():
    rc, out = run("--calc", "step-angle", "--strict-input", "--input-spec", SPEC, "--rotor-teeth", "999")
    assert rc == 2 and "E_INPUT_SOURCE" in out, (rc, out)


def test_risk_label_opt_in_only():
    rc, out = run("--calc", "step-angle", "--strict-input", "--input-spec", SPEC)
    assert rc == 0 and "riskLabel" not in json.loads(out), out
    rc2, out2 = run("--calc", "step-angle", "--risk-label", "--strict-input", "--input-spec", SPEC)
    assert rc2 == 0 and json.loads(out2)["riskLabel"] == "Read-Only / Headless", out2
