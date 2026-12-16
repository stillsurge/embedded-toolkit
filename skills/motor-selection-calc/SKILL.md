---
name: "motor-selection-calc"
description: "电机选型六步的量化工具：机械转速↔电气频率（TI SLLU335 Eq.1）、KV/Kt/Ke 换算（SI 恒等式+TI Eq.3/4）、手测反电动势 Ke=E_PH×T_E/√3（TI Eq.5）、减速机惯量反射 J_L/N² 与惯量比判据、有刷/无刷堵转电流口径、机械功率 P=T·2πn/60。每条带权威出处，惯量比>10 判 FAIL 不和稀泥。当用户说\"3000rpm 7对极电气频率多少\"\"1500KV 对应 Kt\"\"惯量比合不合适\"\"有刷堵转电流多大\"\"这个转速转矩要多少瓦\"时使用。不做磁路/轴承/采购结论，不推荐具体型号，不生成效率地图，不算 FOC 控制参数（用 motor-pid-tuner）。"
license: "MIT"
metadata:
  author: "fangcun"
  version: "1.0.1"
  display_name: "电机本体选型计算"
  display_name_en: "Motor Body Selection Calculator"
  examples_zh:
  - "7 对极 3000rpm 电气频率多少"
  - "1500KV 电机 Kt 是多少"
  - "负载惯量 0.01 减速比 5 惯量比合不合适"
---
# 电机本体选型计算

补的是选型六步**只有知识清单、无计算工具**的缺口。公式全部联网实取权威出处，不用拍脑袋值。

## 30 秒上手

```bash
# 电气频率：7 对极 3000rpm → 350Hz（TI SLLU335 Eq.1）
python scripts/selection.py --calc elec-freq --rpm 3000 --pole-pairs 7

# KV→Kt：1500KV → 0.0063662 Nm/A
python scripts/selection.py --calc kt-ke --kv 1500

# 手测反电动势：峰峰值 E_PH=1000mV、周期 1ms → Ke=0.577350 mV/Hz
python scripts/selection.py --calc bemf-measure --e-ph-mv 1000 --t-e 0.001

# 惯量反射：J_L=0.01, 减速比 5, J_M=0.001 → J_ref=0.0004, ratio=0.4
python scripts/selection.py --calc inertia --j-load 0.01 --j-motor 0.001 --gear-ratio 5

# 堵转口径：有刷 2A → 10~20A；无刷 → 由控制器限流决定
python scripts/selection.py --calc stall-current --rated-current 2 --motor-type brushed

# 机械功率：0.1Nm @ 3000rpm → 31.4159W
python scripts/selection.py --calc power --torque 0.1 --rpm 3000
```

## 公式与出处（联网实取）

| 计算 | 公式 | 来源 |
|---|---|---|
| 电气频率 | `f_e = 极对数 × rpm / 60` | TI SLLU335 Eq.1 |
| BEMF 单位换算 | `mV/Hz = mV/rpm × 60/极对数`；`= Kt(mNm/A) × 2π/极对数` | TI SLLU335 Eq.3/4 |
| 手测 Ke | `Ke = E_PH × T_E / √3` | TI SLLU335 Eq.5 + Fig.3-4 |
| KV↔Kt | `Kt = 60/(2π·KV)`，SI 制 `Kt(Nm/A)=Ke(Vs/rad)` | SI 恒等式 + TI Eq.3/4 |
| 惯量反射 | `J_L/N²`，惯量比 1-5 优秀 / 5-10 可接受 / **>10 物理无解** | awesome-FOC 调试经验第6条 |
| 堵转口径 | 有刷 5-10 倍额定；无刷由控制器限流 | awesome-FOC 选型六步第2步 |
| 机械功率 | `P = T × 2πn/60` | SI 力学定义 |

TI SLLU335 URL：`https://ti.com/lit/pdf/sllu335`

## 三条防坑

1. **Kt=Ke 只在 SI 制成立**：`mV/Hz` 口径要除以极对数——TI SLLU335 Eq.4 明确写了 `2π/极对数`。
2. **惯量比 <1 标 UNVERIFIED**：不在 1-10 经验区间，先确认减速比和惯量输入是否正确，别硬套"优秀"。
3. **两种电机堵转口径不同**：有刷可达额定 5-10 倍（ULN2003 推电机是经典惨案）；无刷/FOC 由控制器限流决定，**套不上这个倍数**。

## 边界

- 不做磁路、轴承、选型采购结论——只做需求→指标的换算与校核。
- 不推荐具体型号；驱动 MOS/采样电阻过流阈值按峰值电流+占空比倒推，用 `motor-powerstage-design`。
- 不生成效率地图（需真实台架数据）；不算 FOC 控制参数，用 `motor-pid-tuner`。

## 复核命令

```bash
python -m pytest -q    # 9 passed
```

变异测试：电气频率 `÷60` 改成 `×60` → 1 项 FAIL（1260000 vs 350），md5 还原。

## 版本记录

| 版本 | 日期 | 变更 |
|---|---|---|
| 1.0.0 | 2026-12-09 | 首发。6 个计算入口，公式来自 TI SLLU335 + awesome-FOC 体系；9 项测试 + 变异测试 |
