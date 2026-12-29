# -*- coding: utf-8 -*-
"""hw-emc-precompliance 离线回归测试。"""
import io
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "scripts"))

import emc_precheck as M  # noqa: E402


def test_selftest_and_slit_exact_numbers():
    assert M.run_offline_selftest() == 0
    s = M.slit_check([15.0, 2.5, 2.0], [1000.0, 6000.0])
    lims = {(r["freqMHz"], r["slitLengthMm"]): (r["lambda20LimitMm"], r["exceedsLambda20"]) for r in s["checks"]}
    assert abs(lims[(1000.0, 15.0)][0] - 14.9896) < 1e-3
    assert lims[(1000.0, 15.0)][1] is True   # 15 mm > 14.9896 mm（1 GHz λ/20）超线
    assert lims[(1000.0, 2.0)][1] is False
    assert abs(lims[(6000.0, 2.5)][0] - 2.4983) < 1e-3
    assert lims[(6000.0, 2.5)][1] is True    # 2.5 mm > 2.4983 mm（6 GHz λ/20）超线
    assert lims[(6000.0, 2.0)][1] is False   # 2.0 mm < 2.4983 mm 未超线


def test_triage_stats_not_root_cause_probability():
    t = M.triage("RE")
    assert t["orderedSteps"][0]["order"] == 1
    assert "环境" in t["orderedSteps"][0]["focus"] or "本底" in t["orderedSteps"][0]["action"]
    assert "不是本板" in t["statisticalContext"]["disclaimer"] or "不是本板各根因的概率" in t["statisticalContext"]["disclaimer"]
    try:
        M.triage("BOGUS")
        raise AssertionError("未知类别应抛 ValueError")
    except ValueError:
        pass


def test_remedy_blocks_hand_mod_and_fake_alternative():
    # 纯铜箔手改：阻断
    r1 = M.remedy_check({"items": [{"issue": "RE", "fix": "接缝贴铜箔", "method_type": "copper_tape", "prototype_only": True, "verified_a_b": True}]})
    assert r1["verdict"] == "blocked_not_producible" and r1["summary"]["errors"] == 1
    # 飞线且替代描述里仍含「手工焊」：阻断
    r2 = M.remedy_check({"items": [{"issue": "ESD", "fix": "飞线加电容", "method_type": "flywire",
                                     "smt_alternative": "由工人手工焊一颗电容", "verified_a_b": True}]})
    assert any(x["id"] == "EMC-REMEDY-NOT-PRODUCIBLE" for x in r2["findings"])
    # 有 SMT 替代但未做正式工艺复测（smt_alternative_verified=False）：不阻断但给 WARN
    r3 = M.remedy_check({"items": [{"issue": "RE", "fix": "贴铜箔", "method_type": "copper_tape",
                                     "smt_alternative": "模切导电衬垫装配压紧", "smt_alternative_verified": False, "verified_a_b": True}]})
    assert r3["summary"]["errors"] == 0 and any(x["id"] == "EMC-SMT-ALT-UNVERIFIED" for x in r3["findings"])
    # 完整闭环：rc=0
    assert M.main(["--selftest"]) == 0


def test_standard_checklist_no_fabricated_limits_and_cli_codes():
    st = M.standard_check("GB/T 18268.1-2025", "power_ac")
    assert len(st["checklist"]) == 1 and st["checklist"][0]["status"] == "CHECKLIST_ONLY"
    # 不输出编造的 dBµV 限值数字键
    assert "limitDbuv" not in st and "limits" not in st
    assert "IEC 61326-1:2020" in st["iecRelation"]
    assert "error" in M.standard_check("UNKNOWN-STD")

    with tempfile.TemporaryDirectory() as td:
        p = os.path.join(td, "p.json")
        io.open(p, "w", encoding="utf-8").write(json.dumps({"items": [{"fix": "x", "method_type": "flywire"}]}, ensure_ascii=False))
        assert M.main(["remedy-check", "--plan", p]) == 1
        p2 = os.path.join(td, "p2.json")
        io.open(p2, "w", encoding="utf-8").write(json.dumps({"items": [
            {"fix": "贴滤波", "method_type": "filter_cap", "prototype_only": False, "verified_a_b": True}
        ]}, ensure_ascii=False))
        assert M.main(["remedy-check", "--plan", p2]) == 0
        assert M.main(["slit", "--length-mm", "-5"]) == 2


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            print("[PASS]", name)
    print("all tests passed")
