# -*- coding: utf-8 -*-
"""hw-part-selection 离线回归测试。"""
import io
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "scripts"))

import part_select as P  # noqa: E402


def _ref():
    return {
        "mpn": "2N2222-REF", "package": "SOT-23", "lifecycle": "active", "stock": 20000,
        "pin_map": {"1": "B", "2": "E", "3": "C"},
        "params": {
            "vceo": {"value": 40, "unit": "V", "direction": "min"},
            "ic_max": {"value": 600, "unit": "mA", "direction": "min"},
            "vcesat": {"value": 300, "unit": "mV", "direction": "max"},
            "icbo": {"value": 0.1, "unit": "uA", "direction": "max"},
        },
    }


def test_pin_function_map_trap_and_unit_conversion():
    assert P.run_offline_selftest() == 0
    # 嘉立创式脚序映射替换事故模拟：都是 SOT-23 三极管，数字 1/2/3 都有，
    # 但候选把 2=C 3=E 对调，且参数全部达标 -> 必须因 P-PIN-FUNC-MAP 拦截
    bad = {
        "mpn": "SOT23-TR-SWAP", "package": "SOT-23", "lifecycle": "active", "stock": 99999,
        "pin_map": {"1": "B", "2": "C", "3": "E"},
        "params": {"vceo": {"value": 40, "unit": "V"}, "ic_max": {"value": 0.8, "unit": "A"},
                   "vcesat": {"value": 0.2, "unit": "V"}, "icbo": {"value": 50, "unit": "nA"}},
    }
    r = P.compare_parts(_ref(), bad)
    ids = {x["id"] for x in r["findings"]}
    assert "P-PIN-FUNC-MAP" in ids and r["selectionStatus"] == "reject", r
    # 参数换算全过（40nA=0.05uA < 0.1uA；0.8A > 0.6A；200mV < 300mV）不得掩盖脚序错误
    assert all(v != "FAIL" for v in r["paramResults"].values())

    # 脚序一致且参数单位换算正确时通过参数核对
    good = json.loads(json.dumps(bad))
    good["pin_map"] = {"1": "B", "2": "E", "3": "C"}
    r2 = P.compare_parts(_ref(), good)
    assert r2["summary"]["errors"] == 0 and r2["summary"]["unverifiedItems"] == 0, r2
    assert r2["selectionStatus"] == "candidate_for_sample_test"


def test_missing_param_unit_or_direction_is_unverified_not_pass():
    ref = _ref()
    cand = {
        "mpn": "MISSING-SPECS", "package": "SOT-23", "lifecycle": "active", "stock": 100,
        "pin_map": {"1": "B", "2": "E", "3": "C"},
        "params": {
            "vceo": {"value": 50, "unit": "V"},  # 缺 direction 在 ref 侧测（下面改 ref）
        },
    }
    r_ref = _ref()
    r_ref["params"]["vceo"] = {"value": 40, "unit": "V"}  # 缺 direction
    out = P.compare_parts(r_ref, cand)
    assert out["paramResults"].get("vceo") != "PASS" and out["selectionStatus"] != "candidate_for_sample_test"

    # 候选缺 ic_max/icbo、单位给错量纲 vcesat 用 A
    cand2 = {
        "mpn": "DIM-ERR", "package": "SOT-23", "lifecycle": "active", "stock": 500,
        "pin_map": {"1": "B", "2": "E", "3": "C"},
        "params": {"vceo": {"value": 45, "unit": "V"}, "vcesat": {"value": 0.2, "unit": "A"}},
    }
    out2 = P.compare_parts(ref, cand2)
    assert out2["paramResults"]["vceo"] == "PASS"
    assert out2["paramResults"]["vcesat"] == "UNVERIFIED_DIM_MISMATCH"
    assert out2["paramResults"].get("ic_max") != "PASS"
    assert out2["selectionStatus"] == "conditional_sample_review"
    assert out2["summary"]["errors"] == 0  # 未判定不伪装成参数 FAIL，但绝不进 candidate_for_sample_test


def test_stock_lifecycle_and_material_change():
    ref = _ref()
    z = dict(_ref(), mpn="INMP441-LIKE-ZERO-STOCK", stock=0)
    r = P.compare_parts(ref, z)
    assert any(x["id"] == "P-STOCK-ZERO" for x in r["findings"]) and r["selectionStatus"] == "reject"

    eol = dict(_ref(), lifecycle="eol")
    assert any(x["id"] == "P-LIFECYCLE-EOL" for x in P.compare_parts(ref, eol)["findings"])

    unk = dict(_ref(), stock=None, lifecycle=None)
    ru = P.compare_parts(ref, unk)
    assert ru["selectionStatus"] == "conditional_sample_review"

    # 28GHz 铜箔粗糙度材质切换
    mat_ref = dict(_ref(), material="copper_roughness_A")
    mat_c = dict(_ref(), material="copper_roughness_B")
    rm = P.compare_parts(mat_ref, mat_c)
    assert any(x["id"] == "P-MATERIAL-BATCH" for x in rm["findings"]) and "31%" in rm["findings"][0]["action"]


def test_battery_current_budget_pullup_and_cli_exit():
    # E6 场景：2.2MΩ 上拉在 3V 下约 1.36µA，叠加在 18.26µA 睡眠电流上
    cb = P.current_budget({
        "states": [{"name": "sleep", "current_uA": 18.26, "duration_s": 9.9}, {"name": "run", "current_uA": 5000, "duration_s": 0.1}],
        "branches": [{"name": "i2c_pullup_2M2", "voltage_v": 3.0, "resistance_ohm": 2200000}],
        "battery_mAh": 1000, "years": 3, "derating": 0.7,
    })
    assert abs(cb["resistiveBranchesAverageCurrent_uA"] - 1.3636) < 1e-3
    # 状态均值 = (18.26*9.9 + 5000*0.1)/10 = 68.0774
    assert abs(cb["stateOnlyAverageCurrent_uA"] - 68.0774) < 1e-3
    # 目标 3 年七折：eff=700mAh / (3*365.25*24h) ≈ 26.62 µA；当前总均值约 69.44 µA 只能撑约 1.15 年 -> 不达标
    assert cb["batteryBudget"]["maxAllowedAvgCurrent_uA"] < 27.0
    assert cb["batteryBudget"]["meetsLifeBudget"] is False
    assert 1.0 < cb["batteryBudget"]["estimatedLifeYears"] < 1.3
    # 若只有纯睡眠（18.26µA）+ 2.2MΩ 上拉（1.3636µA）= 19.62µA，可撑约 4.07 年 -> 达标
    pure_sleep = P.current_budget({
        "states": [{"name": "sleep", "current_uA": 18.26, "duration_s": 10}],
        "branches": [{"name": "pullup", "voltage_v": 3.0, "resistance_ohm": 2200000}],
        "battery_mAh": 1000, "years": 3, "derating": 0.7,
    })
    assert pure_sleep["batteryBudget"]["meetsLifeBudget"] is True
    assert 3.9 < pure_sleep["batteryBudget"]["estimatedLifeYears"] < 4.2
    # 3 年要求 2mA 睡眠常开 -> 超预算
    over = P.current_budget({"states": [{"name": "sleep", "current_uA": 2000, "duration_s": 1}], "battery_mAh": 1000, "years": 3, "derating": 0.7})
    assert over["batteryBudget"]["meetsLifeBudget"] is False

    with tempfile.TemporaryDirectory() as td:
        p = os.path.join(td, "over.json")
        io.open(p, "w", encoding="utf-8").write(json.dumps({"states": [{"current_uA": 2000, "duration_s": 1}], "battery_mAh": 1000, "years": 3, "derating": 0.7}))
        assert P.main(["budget-current", "--profile", p]) == 1
        p0 = os.path.join(td, "ok.json")
        io.open(p0, "w", encoding="utf-8").write(json.dumps({"states": [{"current_uA": 20, "duration_s": 1}], "battery_mAh": 1000, "years": 3, "derating": 0.7}))
        assert P.main(["budget-current", "--profile", p0]) == 0
        assert P.main(["budget-current", "--profile", os.path.join(td, "none.json")]) == 2


def test_convert_unit_rejects_mohm_ambiguity():
    # mΩ/MΩ 大小写归一后同为 mohm，脚本必须拒绝并提示换算成 ohm
    for bad_u in ("mohm", "MΩ", "mΩ", "MOHM"):
        try:
            P.convert_unit(2.2, bad_u)
        except ValueError as e:
            assert "歧义" in str(e)
        else:
            raise AssertionError(f"{bad_u} 应因兆欧/毫欧歧义被拒绝")
    v, dim = P.convert_unit(2200000, "ohm")
    assert abs(v - 2200000.0) < 1e-6 and dim == "ohm"


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            print("[PASS]", name)
    print("all tests passed")
