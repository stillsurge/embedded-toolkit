# 仿真结果四级验收自检（`hw-sim-sanity`）

**作用**：仿真结果四级验收自检：收敛、NaN 拒绝、激励频率/走线延迟/LDO 压差与稳态窗口。

当前版本 **1.0.0**。

## 用法

```bash
python scripts/sim_sanity.py --selftest
python scripts/sim_sanity.py check --csv examples/wave_clean.csv --config examples/config_clean.json
python scripts/sim_sanity.py check --csv examples/wave_faults.csv --config examples/config_fault.json
python scripts/sim_sanity.py check --csv <波形> --config <配置> --strict   # CI / 门禁场景
```

## 实测记录

- `check --csv wave_faults.csv --config config_fault.json` → rc=1，4 个 ERROR：`SIM-NAN-OR-INF`（idle_port 2001/2001 采样非有限，禁止剔除后平均判成功）、`SIM-FREQ-MISMATCH`（sclk 实测 520 ns / 1.9231 MHz vs 期望 200 ns / 5 MHz，偏差 61.54%）、`SIM-DELAY-ORDER-OF-MAG`（50 mm 走线实测 296122.79 ns vs 物理带宽 0.1926–0.5307 ns，差 9.22e5 倍）、`SIM-LDO-IDEAL-SOURCE`（中位输入 1.816 V / 输出 3.230 V，压差 +1.414 V）。
- 退出码纪律：默认 0 只代表无阻断 ERROR，不代表全过；必须读 JSON 的 `summary.unverifiedItems` / `warnings` / `fourLevelStatus` / `limitations`。

## 边界

- 不运行 SPICE 或其他仿真器求解电路，只检查仿真输出的 CSV 波形与运行元信息。
- 不做精确 SI/PI 电磁场建模，不把仿真达标当作实物实测放行依据。
- 只能发现配置/数据层面可观测的异常，不能证明电路拓扑正确；L3 激励核对依赖配置给出的期望频率或周期参数。
