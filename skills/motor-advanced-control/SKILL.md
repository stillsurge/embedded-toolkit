---
name: "motor-advanced-control"
description: "电机高级控制策略与 dq 轴工作点计算：IPMSM 转矩分解（永磁+磁阻）、MTPA 工作点（Microchip MCAF 5.53）、电压圆/电流圆内各转速最大转矩轨迹（恒转矩/弱磁 MTPV/不可达）、无感观测器增益（滑模/龙伯格）、弱磁参数、无感启动（I/F、HFI）、保护阈值、死区补偿、多采样率、抗积分饱和、离散化方法对比。当用户说\"MTPA 怎么算\"\"磁阻转矩占多少\"\"基速多少\"\"这台电机最高能转到多少\"\"弱磁 id 给多少\"\"滑模观测器增益怎么算\"\"保护阈值/I²t 怎么定\"\"死区补偿算多少\"时使用。不算基础 PI 参数（用 motor-pid-tuner），不生成代码（用 motor-codegen-suite），不辨识电机参数（用 motor-identification）。"
license: "MIT"
metadata:
  author: "fangcun"
  version: "1.2.1"
  display_name: "电机控制高级策略"
  display_name_en: "Motor Advanced Control"
  examples_zh:
  - "IPMSM 的 MTPA 电流怎么分配"
  - "48V 母线这台电机基速多少、最高能转到多少"
  - "滑模观测器增益怎么算"
---
# 电机控制高级策略

从 `motor-pid-tuner` v1.3.0 拆出的能力模块（2026-12-09）。函数原样抽取，protection/deadtime-comp 输出经 subprocess 比对与原技能一致。

## 30 秒上手

```bash
python scripts/advanced.py --mode protection --rated-current 10 --vbus 24
python scripts/advanced.py --mode deadtime-comp --vbus 24 --pwm-freq 20 --deadtime 500
python scripts/advanced.py --mode observer --rs 0.052 --ls 8.5e-6 --psi-f 0.000619 --bw 1000
python scripts/advanced.py --mode fieldweak --ls 8.5e-6 --psi-f 0.000619 --rated-speed 1000 --max-speed 3000
python scripts/advanced.py --mode antiwindup --kp 12 --ki 300 --output-limit 10
python scripts/advanced.py --mode multirate --pwm-freq 20 --bw 1000
python scripts/advanced.py --mode discretize --kp 12 --ki 300 --ts 50e-6 --method all
python scripts/advanced.py --mode startup --rs 0.052 --ls 8.5e-6 --psi-f 0.000619 --j 0.001 --kt 0.0065
# dq 轴工作点：转矩分解 / MTPA / 各转速最大转矩轨迹
python scripts/advanced.py --mode torque --pole-pairs 4 --psi-f 0.08 --ld 0.0002 --lq 0.0008 --id -50 --iq 100
python scripts/advanced.py --mode mtpa --pole-pairs 4 --psi-f 0.08 --ld 0.0002 --lq 0.0008 --iq 100
python scripts/advanced.py --mode dq-trajectory --pole-pairs 4 --psi-f 0.12 --ld 0.00008 --lq 0.00008 --rs 0.008 --vbus 540 --imax 200 --rpm-list 3000 6200 9000
```

## 模式

| 模式 | 功能 |
|---|---|
| `observer` | 滑模/龙伯格观测器增益 |
| `fieldweak` | 弱磁参数（电压圆/电流圆） |
| `startup` | 无感启动（I/F、HFI、转换速度） |
| `protection` | 过流/过压/过温/堵转/I²t 阈值 |
| `deadtime-comp` | 死区补偿数值 |
| `multirate` | 多采样率配置 |
| `antiwindup` | 抗积分饱和三方法对比 |
| `discretize` | 离散化方法对比 |
| `torque` | `Te=1.5p[ψf·iq+(Ld−Lq)·id·iq]`，分解永磁转矩与磁阻转矩 |
| `mtpa` | 给 `--iq` 或 `--is` 求 MTPA 工作点；输出相对 id=0 的电流节省；`Ld≈Lq` 退化为 id=0 |
| `dq-trajectory` | 各转速在电压极限 ∩ 电流极限内的最大转矩点；分恒转矩/弱磁(MTPV)/同时受限/不可达 |

## 物理边界

零速无感无信息源、凸极性前提、惯量比 >10——这些是物理边界，本技能只给参数与判据，不做虚假承诺；症状排障走 `embedded-foc-diagnose`。

**dq 轴计算的边界**：Ld/Lq 取恒定值，不含饱和与交叉饱和，重载时 MTPA 点会偏移（量产应按饱和电感或台架转矩表查表）；id<0 有去磁风险，须核对特征电流 `−ψf/Ld` 与磁钢去磁拐点。`fieldweak` 只按 SPMSM 单电感口径，IPMSM 的弱磁轨迹请用 `dq-trajectory`。

## 来源与验证

函数从 `motor-pid-tuner` v1.3.0 原样抽取到 `scripts/core.py`；dq 轴计算在 `scripts/dq_calc.py`。零第三方依赖、纯标准库离线。

## 版本记录

| 版本 | 日期 | 变更 |
|---|---|---|
| 1.2.0 | 2026-12-09 | 补 `torque`/`mtpa`/`dq-trajectory` 三个 dq 轴入口，闭合"人设声称 MTPA、全仓无公式"的缺口；MTPA 用 Microchip MCAF 5.53，测试用网格极值搜索验证解析点；`fieldweak` 在 max_speed 未超过基速时显式提示 NOT_IN_FW_REGION（此前静默输出单点 Id=0）；21 项测试 |
| 1.1.1 | 2026-12-09 | 修 CLI 参数绑定错位（fieldweak 电感/磁链互换、startup 位置参数错位） |
