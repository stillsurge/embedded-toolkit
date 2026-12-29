# -*- coding: utf-8 -*-
"""pin_threeway_check 回归测试：三方核对、A6 显式目标、物理属性≠ERC、网络标签告警。"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SCRIPT = os.path.join(ROOT, "scripts", "pin_threeway_check.py")
EX = os.path.join(ROOT, "examples")


def run(*args):
    r = subprocess.run([sys.executable, SCRIPT] + list(args), cwd=ROOT,
                       capture_output=True, text=True, encoding="utf-8",
                       errors="replace", timeout=30)
    return r.returncode, (r.stdout or "") + (r.stderr or "")


def test_selftest():
    rc, out = run("--selftest")
    assert rc == 0 and "OK" in out, out


def test_audit_requires_explicit_target_a6():
    rc, out = run("audit", "--spec", os.path.join(EX, "pin_threeway_spec_clean.json"), "--format", "json")
    assert rc == 2, out
    assert "A6" in out


def test_audit_clean_and_sot23_swap(tmp_path):
    clean = os.path.join(EX, "pin_threeway_spec_clean.json")
    rc, out = run("audit", "--spec", clean, "--refdes", "Q1", "--format", "json")
    assert rc == 0, out
    d = json.loads(out)
    assert d["status"] == "PASS_CHECKED_ITEMS" and d["selectionMode"] == "explicit_refdes"
    assert d["letterMappingAdvice"], "Q 前缀器件必须给字母映射提醒"

    swap = os.path.join(EX, "pin_threeway_spec_sot23_swap.json")
    rc, out = run("audit", "--spec", swap, "--all", "--format", "json")
    assert rc == 1, out
    d = json.loads(out)
    codes = {i["code"] for i in d["issues"]}
    assert "PT-LETTER-MAP-CONFLICT" in codes
    assert "PT-SAME-PKG-PINOUT-DIFF" in codes, "同 SOT-23 封装脚序差异必须检出"


def test_audit_missing_datasheet_is_unverified(tmp_path):
    spec = tmp_path / "nods.json"
    spec.write_text(json.dumps({"components": {
        "U1": {"package": "QFN32", "symbolPins": {"1": "VDD", "2": "GND"},
               "footprintPads": ["1", "2"]}
    }}), encoding="utf-8")
    rc, out = run("audit", "--spec", str(spec), "--refdes", "U1", "--format", "json")
    assert rc == 0, out
    d = json.loads(out)
    assert d["status"] == "CONDITIONAL_UNVERIFIED"
    assert d["unverified"][0]["status"] == "UNVERIFIED"

    rc2, _ = run("audit", "--spec", str(spec), "--refdes", "U999", "--format", "json")
    assert rc2 == 1, "显式位号不存在必须报错，不能静默跳过"


def test_physical_separate_from_erc_and_labels():
    nl = os.path.join(EX, "physical_labels_sample.netlist.json")
    rc, out = run("physical", "--netlist", nl, "--format", "json")
    assert rc == 0, out
    d = json.loads(out)
    assert d["ercIncluded"] is False and d["ercResult"] is None
    codes = {f["code"] for f in d["physicalPropertyCheck"]["findings"]}
    assert "PHY-FOOTPRINT-EMPTY" in codes
    assert "PHY-FOOTPRINT-EMPTY" not in {f.get("code") for f in d["physicalPropertyCheck"].get("erc", [])}

    rc, out = run("labels", "--netlist", nl, "--format", "json")
    assert rc == 0, out
    d = json.loads(out)
    nets = {g["netLabel"] for g in d["labelConnectionGroups"]}
    assert nets == {"3V3", "I2C_SDA", "I2C_SCL"}
    sda = next(g for g in d["labelConnectionGroups"] if g["netLabel"] == "I2C_SDA")
    assert sda["members"] == ["J1.1", "R1.2"]
    cross = {x["netLabel"] for x in d["crossSheetLabelNets"]}
    assert "3V3" in cross


def test_bad_json_returns_2(tmp_path):
    bad = tmp_path / "bad.json"
    bad.write_text("{not json", encoding="utf-8")
    rc, _ = run("physical", "--netlist", str(bad))
    assert rc == 2
