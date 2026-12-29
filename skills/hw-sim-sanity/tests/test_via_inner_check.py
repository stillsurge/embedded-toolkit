# -*- coding: utf-8 -*-
"""过孔内层接入专项测试：抓真开路，同时锁住『跨层非期望连接不误判开路』。"""
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "scripts"))

import via_inner_check as VIC  # noqa: E402


def base_spec():
    return json.load(io.open(os.path.join(ROOT, "examples", "vias_inner_clean.json"), encoding="utf-8"))


def test_clean_fixture_and_nfp_signal_via_not_false_flagged():
    r = VIC.check_vias(base_spec())
    assert r["summary"]["errors"] == 0, r
    assert r["summary"]["warnings"] == 0, r
    assert r["verifiedExpectedConnectionCount"] == 1


def test_many_inner_planes_nonfunctional_removal_zero_false_disconnects():
    # 模拟总纲「两版板 10/14 误判断开」场景：信号过孔跨 8 个内层平面，全部非功能焊盘移除（不期望连任何平面）
    stack = [{"name": "L1"}] + [{"name": f"PL{i}", "type": "plane", "net": f"PLN{i}"} for i in range(2, 10)] + [{"name": "L10"}]
    vias = [{"id": f"VS{i}", "net": f"SIG{i}", "startLayer": "L1", "endLayer": "L10",
             "expectedInnerLayers": [], "connectedInnerLayers": [], "innerEvidenceSource": "NFP 设计确认记录"} for i in range(14)]
    r = VIC.check_vias({"stackup": stack, "vias": vias})
    assert r["summary"]["errors"] == 0 and r["summary"]["warnings"] == 0 and r["unverified"] == []


def test_intended_inner_missing_and_outside_barrel_caught():
    s1 = base_spec()
    s1["vias"][0]["connectedInnerLayers"] = []
    r1 = VIC.check_vias(s1)
    assert any(e["code"] == "VIA-INNER-INTENDED-CONNECTION-MISSING" for e in r1["errors"])

    s2 = base_spec()
    s2["vias"][0]["expectedInnerLayers"] = ["L4"]  # endLayer is L4? set endLayer L2 so L3 outside span
    s2["vias"][0]["endLayer"] = "L2"
    s2["vias"][0]["expectedInnerLayers"] = ["L3"]
    r2 = VIC.check_vias(s2)
    assert any(e["code"] == "VIA-EXPECTED-OUTSIDE-BARREL-SPAN" for e in r2["errors"])


def test_net_mismatch_and_unexpected_net_bridge_caught():
    s1 = base_spec()
    s1["vias"][0]["net"] = "3V3"  # connected to L2 whose stackup net is GND
    r1 = VIC.check_vias(s1)
    assert any(e["code"] == "VIA-INNER-NET-MISMATCH" for e in r1["errors"])

    s2 = base_spec()
    s2["vias"][1]["connectedInnerLayers"] = ["L3"]  # PWM_HS signal connected to L3 (3V3 plane) unexpectedly
    r2 = VIC.check_vias(s2)
    assert any(e["code"] == "VIA-UNEXPECTED-NET-CONNECTION" for e in r2["errors"])


def test_missing_evidence_source_unverified_and_strict_cli(tmp_path):
    s = base_spec()
    del s["vias"][0]["innerEvidenceSource"]
    r = VIC.check_vias(s)
    assert r["unverified"] and r["summary"]["errors"] == 0
    # strict CLI with extra inner connection warning returns 1
    s2 = base_spec()
    # 信号过孔未声明期望连 L3，但实际报告连到了同网 3V3 的 L3 -> 产生 VIA-EXTRA-INNER-CONNECTION WARN
    s2["vias"][1]["net"] = "3V3"
    s2["vias"][1]["connectedInnerLayers"] = ["L3"]
    p = tmp_path / "w.json"
    p.write_text(json.dumps(s2, ensure_ascii=False), encoding="utf-8")
    assert VIC.main(["--spec", str(p), "--strict"]) == 1
    assert VIC.main(["--spec", str(p)]) == 0
