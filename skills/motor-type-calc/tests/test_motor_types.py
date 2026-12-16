# -*- coding: utf-8 -*-
"""三类电机计算测试：期望值来自权威资料的公开算例，手算核对。"""
import importlib.util
import json
import math
import os
import subprocess
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CLI = os.path.join(ROOT, "scripts", "motor_types.py")

_spec = importlib.util.spec_from_file_location("mt", CLI)
mt = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(mt)


def run(args, expect=0):
    out = subprocess.run([sys.executable, CLI] + args, capture_output=True,
                         text=True, encoding="utf-8")
    assert out.returncode == expect, out.stdout + out.stderr
    return json.loads(out.stdout)


def test_brushed_speed_and_stall():
    """ROHM 式：12V, Ia=2A, R=1Ω, Ke=0.01V/rpm → (12-2)/0.01=1000rpm。"""
    r = mt.brushed_speed(12, 2, 1, 0.01)
    assert r["speed_rpm"] == pytest.approx(1000.0)
    assert r["back_emf_V"] == pytest.approx(10.0)
    s = mt.brushed_stall(12, 1, 0.01)
    assert s["I_stall_A"] == pytest.approx(12.0)
    assert s["T_stall_Nm"] == pytest.approx(0.12)


def test_stepper_step_angle_standard():
    """50 齿×4 → 1.8°，200 步/圈，整步 90 电气度。"""
    r = mt.stepper_step_angle(50, 4)
    assert r["step_angle_deg"] == pytest.approx(1.8)
    assert r["steps_per_rev"] == 200
    assert r["electrical_deg_per_full_step"] == pytest.approx(90.0)


def test_stepper_speed():
    """1000Hz × 200 步 → 300rpm。"""
    r = mt.stepper_speed(1000, 200)
    assert r["speed_rpm"] == pytest.approx(300.0)


def test_stepper_position_error_half_holding():
    """TL=0.25, Th=0.5, Nr=50 → arcsin(0.5)/50 = 0.6°（权威算例）。"""
    r = mt.stepper_position_error(0.25, 0.5, 50)
    assert r["error_deg"] == pytest.approx(0.6, abs=1e-4)
    assert r["error_percent_of_step"] == pytest.approx(33.333, abs=0.01)


def test_stepper_overload_fails():
    """负载 > 保持转矩 → FAIL 丢步，不和稀泥。"""
    r = mt.stepper_position_error(0.6, 0.5, 50)
    assert r["verdict"]["status"] == "FAIL"
    assert r["error_deg"] is None


def test_stepper_phase_current_uln2003():
    """5V, Vce=1V, 2.8Ω → (5-1)/2.8=1.4286A。"""
    r = mt.stepper_phase_current(5, 1.0, 2.8)
    assert r["I_phase_A"] == pytest.approx(4 / 2.8, rel=1e-6)


def test_induction_sync_speed_standard():
    """4极50Hz → 120×50/4 = 1500rpm（权威算例）。"""
    r = mt.induction_sync_speed(50, 4)
    assert r["sync_speed_rpm"] == pytest.approx(1500.0)


def test_induction_slip_standard():
    """1500 同步, 1450 实际 → 3.33%（权威算例）。"""
    r = mt.induction_slip(1500, 1450)
    assert r["slip_percent"] == pytest.approx(3.3333, abs=0.001)
    assert r["verdict"]["status"] == "PASS"


def test_induction_slip_zero_fails():
    """s=0 无转矩，带载物理不可能 → FAIL。"""
    r = mt.induction_slip(1500, 1500)
    assert r["verdict"]["status"] == "FAIL"


def test_induction_vf():
    """25Hz/50Hz 额定 400V → 200V 恒磁通；60Hz → 400V 弱磁封顶。"""
    a = mt.induction_vf(25, 50, 400)
    assert a["V_output_V"] == pytest.approx(200.0)
    assert a["region"] == "恒磁通(V/f)"
    b = mt.induction_vf(60, 50, 400)
    assert b["V_output_V"] == pytest.approx(400.0)
    assert b["region"] == "弱磁(电压封顶)"


def test_induction_torque():
    """T = 9550×4kW/1440rpm = 26.53Nm。"""
    r = mt.induction_torque_from_power(4, 1440)
    assert r["T_Nm"] == pytest.approx(9550 * 4 / 1440, rel=1e-6)


def test_bad_input_fails_closed():
    d = run(["--calc", "ind-sync-speed", "--f", "50", "--poles", "3"], expect=1)
    assert "error" in d
