# -*- coding: utf-8 -*-
"""hw-sim-sanity 离线回归测试。"""
import io
import json
import math
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "scripts"))

import sim_sanity as S  # noqa: E402


def make_wave(td, name="w.csv", period_ns=200.0, freq_expected_hz=5e6, ldo_vin=3.8, ldo_vout=3.3,
              nan_port=True, solver_converged=True, drop_signal=False, nonmono=False):
    lines = ["time,sclk,ldo_vin,ldo_vout"]
    cols = ["idle_port"] if nan_port else []
    if drop_signal:
        lines[0] += ""
    for extra in cols:
        lines[0] += "," + extra
    dt_ns = 2.0
    for k in range(10000):
        t_ns = k * dt_ns
        if nonmono and k == 5000:
            t_ns -= 50.0  # 制造时间倒退
        phase = (t_ns % period_ns) / period_ns
        sclk = 3.3 if phase < 0.5 else 0.0
        row = [f"{t_ns*1e-9:.12f}", f"{sclk:.3f}", f"{ldo_vin:.4f}", f"{ldo_vout:.4f}"]
        if nan_port:
            row.append("NaN")
        lines.append(",".join(row))
    p = os.path.join(td, name)
    io.open(p, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    cfg = {
        "solver": {"exit_code": 0, "converged": solver_converged, "dropped_signals": ["clk_missing"] if drop_signal else []},
        "signals": {"sclk": {"expect_freq_hz": freq_expected_hz, "freq_tolerance_rel": 0.05}},
        "ldos": [{"name": "u_ldo", "vin_signal": "ldo_vin", "vout_signal": "ldo_vout", "min_drop_v": 0.1}],
        "limits": [{"signal": "ldo_vout", "min": 3.2, "max": 3.4}],
    }
    return p, cfg


def test_clean_wave_passes_all_four_levels():
    assert S.run_offline_selftest() == 0
    with tempfile.TemporaryDirectory() as td:
        p, cfg = make_wave(td, nan_port=False)
        r = S.check_simulation(p, cfg)
        assert r["summary"]["errors"] == 0, r
        assert r["fourLevelStatus"]["L1"] == "PASS_WITHIN_CHECKED_SCOPE"
        assert r["fourLevelStatus"]["L2"] == "PASS_WITHIN_CHECKED_SCOPE"
        assert "仿真达标不等于实测达标" in r["limitations"][0]


def test_pulse_520ns_against_5_10_20_40mhz():
    # 总纲案例：SPI 标称 5/10/20/40 MHz，但 PULSE 周期全是 520 ns（≈1.923 MHz）
    with tempfile.TemporaryDirectory() as td:
        p, _ = make_wave(td, period_ns=520.0, nan_port=False)
        for mhz in (5, 10, 20, 40):
            cfg = {"solver": {"exit_code": 0, "converged": True},
                   "signals": {"sclk": {"expect_freq_hz": mhz * 1e6, "freq_tolerance_rel": 0.05}}}
            r = S.check_simulation(p, cfg)
            fm = [f for f in r["findings"] if f["id"] == "SIM-FREQ-MISMATCH"]
            assert len(fm) == 1, (mhz, r)
            assert "520.000 ns" in fm[0]["detail"]


def test_nan_and_dropped_signal_and_nonmonotonic_block_success():
    with tempfile.TemporaryDirectory() as td:
        # NaN 存在但 limits 只看 ldo_vout 全好：也必须因为 idle_port NaN 判 ERROR
        p1, cfg1 = make_wave(td, "nan.csv", nan_port=True)
        r1 = S.check_simulation(p1, cfg1)
        assert r1["verdict"] == "issues_found" and any(f["id"] == "SIM-NAN-OR-INF" for f in r1["findings"])
        # limits 指向 NaN 列本身 -> BLOCKED_BY_NAN 不剔除求均值
        cfg1b = dict(cfg1, limits=[{"signal": "idle_port", "min": 0, "max": 1}])
        r1b = S.check_simulation(p1, cfg1b)
        assert r1b["limitChecks"][0]["result"] == "BLOCKED_BY_NAN"

        # dropped_signals 里含被检查信号 -> 拒绝「剔除未收敛信号后判通过」
        p2, cfg2 = make_wave(td, "drop.csv", nan_port=False, drop_signal=True)
        cfg2["signals"]["clk_missing"] = {"expect_freq_hz": 5e6}
        r2 = S.check_simulation(p2, cfg2)
        assert any(f["id"] == "SIM-REQUIRED-SIGNAL-MISSING" for f in r2["findings"])
        assert "clk_missing" in r2["excludedFromVerdict"]

        # solver 不收敛 + 时间倒退
        p3, cfg3 = make_wave(td, "bad_solve.csv", nan_port=False, solver_converged=False, nonmono=True)
        r3 = S.check_simulation(p3, cfg3)
        ids3 = {f["id"] for f in r3["findings"]}
        assert "SIM-SOLVER-FAIL" in ids3 and "SIM-TIME-NOT-MONOTONIC" in ids3


def test_ldo_ideal_source_and_propagation_delay_million_x():
    with tempfile.TemporaryDirectory() as td:
        p, cfg = make_wave(td, "ldo.csv", ldo_vin=1.816, ldo_vout=3.23, nan_port=False)
        cfg["propagation"] = [{"name": "50mm_trace", "length_mm": 50, "measured_delay_ns": 296122.79}]
        r = S.check_simulation(p, cfg)
        ids = {f["id"] for f in r["findings"]}
        assert "SIM-LDO-IDEAL-SOURCE" in ids and "SIM-DELAY-ORDER-OF-MAG" in ids, r
        # 物理范围检查：50 mm 在 er_eff 3.0~4.5 下应在 0.28~0.36 ns 区间，正常 0.32 ns 延迟不应误报
        p_ok, cfg_ok = make_wave(td, "ldo_ok.csv", nan_port=False)
        cfg_ok["propagation"] = [{"name": "50mm_trace", "length_mm": 50, "measured_delay_ns": 0.32}]
        r_ok = S.check_simulation(p_ok, cfg_ok)
        assert not any(f["id"] in ("SIM-LDO-IDEAL-SOURCE", "SIM-DELAY-ORDER-OF-MAG") for f in r_ok["findings"]), r_ok


def test_cli_exit_codes_and_constant_unassessed_signal():
    with tempfile.TemporaryDirectory() as td:
        p, cfg = make_wave(td, "clean.csv", nan_port=False)
        cp = os.path.join(td, "cfg.json")
        io.open(cp, "w", encoding="utf-8").write(json.dumps(cfg))
        assert S.main(["check", "--csv", p, "--config", cp]) == 0
        assert S.main(["check", "--csv", p, "--config", os.path.join(td, "none.json")]) == 2
        assert S.main(["check", "--csv", os.path.join(td, "none.csv"), "--config", cp]) == 2
        # 不给 config 时只跑完整性，不假装验收了电性能
        assert S.main(["check", "--csv", p]) == 0


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            print("[PASS]", name)
    print("all tests passed")
