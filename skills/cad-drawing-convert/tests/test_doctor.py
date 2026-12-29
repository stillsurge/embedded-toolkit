# -*- coding: utf-8 -*-
"""doctor 子命令 A13 就绪清单回归：结构完整、无输入文件也能跑、--selftest 不受影响。"""
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENTRY = os.path.join(ROOT, "scripts", "cad_convert.py")


def run(*args):
    r = subprocess.run([sys.executable, ENTRY] + list(args), cwd=ROOT,
                       capture_output=True, text=True, encoding="utf-8",
                       errors="replace", timeout=30)
    return r.returncode, (r.stdout or "") + (r.stderr or "")


def test_doctor_outputs_ready_and_notready_with_nextstep():
    rc, out = run("doctor")
    assert rc == 0, out
    d = json.loads(out)
    assert d["mode"] == "doctor"
    assert d["riskLabel"] == "Read-Only / Headless"
    assert d["readyItems"] and all("evidence" in x for x in d["readyItems"])
    assert d["notReadyCount"] == len(d["notReady"])
    assert d["readyCount"] + d["notReadyCount"] == len(d["readyItems"]) + len(d["notReady"])
    for item in d["notReady"]:
        assert item.get("nextStep"), "未就绪项必须给 nextStep: %r" % item
    keys = {x["item"] for x in d["readyItems"]} | {x["item"] for x in d["notReady"]}
    assert "python" in keys and "py:ezdxf" in keys and "cjk_font" in keys


def test_help_lists_doctor_and_selftest_ok():
    rc, out = run("--help")
    assert rc == 0 and "doctor" in out
    rc, out = run("--selftest")
    assert rc == 0 and '"selftest": "ok"' in out
