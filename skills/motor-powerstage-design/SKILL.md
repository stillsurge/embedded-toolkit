---
name: "motor-powerstage-design"
description: "电机驱动 L0/L1 层的器件选型计算：制动电阻初选（Rb≈Vdc²/Pmax）、单电阻采样最小窗口 Tmin、功率管耐压裕量（按母线+尖峰留 1.2 倍，档位 1200/1700/3300V）。母线电容容值反推（`C=Ipp/(8·f·(ΔV−Ipp·ESR))`，不给允许纹波电压时 UNVERIFIED）、两相采样重构三相与 dq 电流（KCL + Clarke + Park，含零偏与三相和校验）。每条输出带权威出处（awesome-FOC Q15/Q17、调试经验第2条）。当用户问\"制动电阻怎么选\"\"采样窗口够不够\"\"MOS 耐压裕量怎么算\"\"母线电容给多少\"\"两相采样怎么重构第三相\"时使用。不算保护阈值（用 motor-advanced-control protection）、不做症状排障（用 embedded-foc-diagnose）、不给\"精确设计\"承诺——所有结果都是初选，需最恶劣工况校核与示波器确认。"
license: "MIT"
metadata:
  author: "fangcun"
  version: "1.2.1"
  display_name: "功率级选型计算"
  display_name_en: "Motor Power Stage Selection"
  examples_zh:
  - "母线纹波 5A、允许纹波 1V，电容至少多大"
  - "48V 母线最大制动功率 200W，制动电阻选多大"
  - "单电阻采样的最小窗口怎么算"
---
# 功率级选型计算（L0/L1）

补的是 `motor-pid-tuner` 完全不覆盖的底层——它从"已知电机参数算 PI"开始，本技能管**器件怎么选**。

**边界**：只做初选，不算保护阈值（那是 `motor-advanced-control --mode protection`），不做排障（那是 `embedded-foc-diagnose`），不给"精确设计"承诺。所有结果都要按最恶劣工况校核、用示波器确认。

## 30 秒上手

```bash
# 制动电阻：48V 母线，最大制动功率 200W，斩波开启电压相对过压阈值下调 25V
python scripts/powerstage_calc.py --calc brake-resistor --vdc 48 --pmax 200 --chop-delta 25

# 采样窗口：四段延迟求和
python scripts/powerstage_calc.py --calc sampling-window --deadtime-ns 500 --driver-delay-ns 200 --opamp-settle-ns 800 --adc-hold-ns 300

# MOS 耐压：母线 48V + 尖峰 20V，待选器件 100V
python scripts/powerstage_calc.py --calc vds-margin --vdc 48 --spike 20 --vds 100

# 母线电容：纹波 5A、20kHz、允许纹波 1V、ESR 0.1Ω → 反推容值（不给 --dv-allow 时如实 UNVERIFIED）
python scripts/powerstage_calc.py --calc bus-cap --i-ripple 5 --freq 20000 --dv-allow 1 --esr 0.1

# 两相采样重构：ia=0、ib=1、电角度 90° → 第三相、αβ、dq；给 --ic 时做三相和零偏校验
python scripts/powerstage_calc.py --calc current-recon --ia 0 --ib 1 --theta-el 90 --ic -1
```

## 四态判据

- `PASS`：输入齐、公式适用、结果满足判据。
- `FAIL`：明确不满足（如器件耐压低于 `(Vbus+尖峰)×1.2`）。
- `UNVERIFIED`：**缺输入时不编默认值**（如母线电容缺允许纹波电压）。
- `NA`：不涉及。

## 公式与出处（全部可追溯）

| 计算 | 公式 | 来源 |
|---|---|---|
| 制动电阻 | `Rb ≈ Vdc²/Pmax` | awesome-FOC interview Q17 |
| 斩波频率 | 1~10 kHz，占空比闭环调压 | Q17 |
| 斩波开启电压 | 相对过压阈值（1.2×Vbus）下调 20~30V | Q17 + pid-tuner protection 口径 |
| 采样窗口下限 | `Tmin ≈ 死区+驱动延迟+运放建立+ADC采样保持` | 调试与测量经验 第2条 |
| MOS 耐压 | `(Vbus+尖峰)×1.2`，档位 1200/1700/3300V | Q15 |
| 电气频率 | `转速×极对数÷60`，采样取 10~20 倍起步 | 选型六步 第5步 |
| 母线电容 | `C = Ipp/(8·f·(ΔV_allow − Ipp·ESR))`；`ESR_max = ΔV_allow/Ipp` | 电容三角纹波基本式 ΔV=Ipp/(8fC) |
| 电流重构 | `ic=−ia−ib`；`iβ=(ib−ic)/√3`；`id/iq` Park 变换 | KCL + 等幅值 Clarke（2/3 系数）+ Park |

详细判据见 [references/powerstage-notes.md](references/powerstage-notes.md)。

## 三条防坑纪律

1. **功率管档位**：按母线+尖峰留裕量，"2000V"不是标准档位（Q15）。
2. **栅极电阻**：不要张嘴就"加大栅极电阻"——损耗、发热、交越风险都跟着来（Q15）。先优化回路再调阻尼。
3. **制动电阻功率**：按最恶劣工况（持续下放/反复急停）校核，不是按峰值那一下（Q17）。不接制动电阻时母线电容可能过压损坏。

## 复核命令

```bash
python -m pytest tests/test_powerstage.py -q    # 23 passed
```

两组变异测试（制动电阻公式改错、斩波电压口径回退）分别被测试抓到并 md5 还原。

## 版本记录

| 版本 | 日期 | 变更 |
|---|---|---|
| 1.2.0 | 2026-12-09 | bus-cap 从"只回 UNVERIFIED 的半成品"补成实算（给 `--dv-allow`/`--esr` 反推容值，ESR 占满预算直接报错）；新增 `current-recon` 两相采样重构；期望值手算（31.25µF、ESR 0.1Ω 时 62.5µF、iβ=2/√3）；23 项测试 |
| 1.1.1 | 2026-12-09 | 修 `_check_positive` 误拦：默认 0 的 i-ripple/freq 曾做全局正性校验，致 3/4 官方示例 exit 1；键列表收敛到 vdc/pmax/vds，各计算函数内部校验兜底。补 5 项 CLI 契约测试 |
| 1.1.0 | 2026-12-09 | 补异常护栏与参数校验；10 项测试 |
| 1.0.0 | 2026-12-09 | 首发。4 个计算入口，全部带 source；缺输入 UNVERIFIED；10 项测试 + 2 组变异测试 |
