# 制板贴片投产前检查（`hw-dfm-release`）

**作用**：发板贴片前核对 Gerber/钻孔原点平移缩放、BOM/CPL 对账、钢网面积比与拼板硬尺寸。

当前版本 **1.0.0**。

## 用法

```bash
python scripts/dfm_check.py --selftest
python scripts/dfm_check.py gerber examples/gerber_clean
python scripts/dfm_check.py bom-cpl examples/bom_problem.csv --cpl examples/cpl_problem.csv
python scripts/dfm_check.py stencil --mode area-ratio --pad-l 1.2 --pad-w 0.6 --stencil-t 0.12
python scripts/dfm_check.py panel examples/panel_problem.json
```

## 实测记录

- `stencil --mode area-ratio --pad-l 1.2 --pad-w 0.6 --stencil-t 0.12` → rc=0，areaRatio 1.6667 ≥ 阈值 0.66，`passedThreshold=true`；附 1 条 unverified（密引脚开口偏差 >10% 时短路风险上升，须同时核对钢网加工公差）。
- `panel examples/panel_problem.json` → rc=1，5 ERROR + 3 WARN：`P-VCUT-EDGE`（V-CUT 离板边 0.2 mm < 0.4 mm）、`P-CNC-EDGE`（锣边距 0.1 mm < 0.3 mm）、`P-GROOVE-CUTTER`（凹槽 0.5 mm < 铣刀直径 0.8 mm，铣不出来）、`P-VCUT-CASTELLATED`（半孔处安排 V-CUT）、`P-RAIL-WIDTH`（工艺边 3.0 mm < 5 mm）等。

## 边界

- 不做 Gerber 光栅化成图、铺铜重建与完整开短路 CAM 签核，不替代板厂工艺能力审核与投产签字。
- 不做高速/射频/阻抗/热场数值仿真；不内置企业未公开的专有规则阈值（`rulepack_engine.py` 只提供参数化模板与自定义规则引擎）。
- IPC-D-356A 在未显式传 `--units` 且文件无明确 P UNITS 时按 INCH 4 位小数假设并列入 unverified；阻抗 Readme 只核四件套资料齐整与 coupon 距离，不算叠层阻抗线宽。
