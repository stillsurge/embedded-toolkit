# -*- coding: utf-8 -*-
"""元器件批次一致性核对与四维报告测试。"""
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "scripts"))

import batch_and_report as BR  # noqa: E402


def test_batch_clean_passes_and_no_threshold_unverified():
    p = os.path.join(ROOT, "examples", "batch_clean.json")
    spec = json.load(io.open(p, encoding="utf-8"))
    r = BR.check_batch(spec)
    assert r["summary"]["errors"] == 0 and r["dielectrics"] == ["X7R"]
    # 去掉跨度阈值后 span 事实保留，但超期判定进 unverified 不伪造通过
    spec2 = json.loads(json.dumps(spec))
    del spec2["rules"]["maxDateCodeSpanWeeks"]
    r2 = BR.check_batch(spec2)
    assert r2["dateCodeMaxSpanWeeks"] == 1
    assert any("未提供 rules.maxDateCodeSpanWeeks" in u for u in r2["unverified"])


def test_batch_dielectric_mix_bad_datecode_span_and_missing_lot():
    base = json.load(io.open(os.path.join(ROOT, "examples", "batch_clean.json"), encoding="utf-8"))
    b1 = json.loads(json.dumps(base))
    b1["items"][1]["dielectric"] = "C0G"
    r1 = BR.check_batch(b1)
    assert any(e["code"] == "BATCH-DIELECTRIC-MIX" for e in r1["errors"])

    b2 = json.loads(json.dumps(base))
    b2["items"][1]["dateCode"] = "2699"
    r2 = BR.check_batch(b2)
    assert any(e["code"] == "BATCH-DATECODE-INVALID" for e in r2["errors"])

    b3 = json.loads(json.dumps(base))
    b3["items"][1]["dateCode"] = "2630"  # span 25 weeks? (53-1 grid: week 5 to week 30 -> 25)
    b3["items"][0]["dateCode"] = "2601"  # 2601 -> week0, 2630 -> week29 -> span 29 > 26
    r3 = BR.check_batch(b3)
    assert r3["dateCodeMaxSpanWeeks"] == 29
    assert any(e["code"] == "BATCH-DATECODE-SPREAD-OVER-LIMIT" for e in r3["errors"])

    b4 = json.loads(json.dumps(base))
    b4["items"][0]["lotId"] = ""
    r4 = BR.check_batch(b4)
    assert any("缺 lotId 或 dateCode" in u for u in r4["unverified"])


def test_four_dim_report_markdown_and_a1_out(tmp_path, capsys):
    ref = os.path.join(ROOT, "examples", "ref_transistor.json")
    cand = os.path.join(ROOT, "examples", "cand_ok.json")
    batch = os.path.join(ROOT, "examples", "batch_clean.json")
    outp = tmp_path / "report.md"
    rc = BR.main(["report", "--ref", ref, "--cand", cand, "--batch", batch, "--out", str(outp)])
    assert rc == 0
    txt = io.open(outp, encoding="utf-8").read()
    for h in ("### 1. 参数对比", "### 2. 封装对比", "### 3. 脚序（功能脚序映射）对比", "### 4. 工艺 / 物料 / 库存对比"):
        assert h in txt
    assert "不是量产替换批准" in txt


def test_four_dim_report_without_batch_declares_unverified(tmp_path):
    ref = os.path.join(ROOT, "examples", "ref_transistor.json")
    cand = os.path.join(ROOT, "examples", "cand_ok.json")
    outp = tmp_path / "report2.md"
    assert BR.main(["report", "--ref", ref, "--cand", cand, "--out", str(outp)]) == 0
    assert "未提供批次 JSON：本报告未覆盖来料批次一致性维度" in io.open(outp, encoding="utf-8").read()
