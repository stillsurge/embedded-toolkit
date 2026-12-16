---
name: "motor-codegen-suite"
description: "电机控制代码生成与 SVPWM 数值计算：七段式 SVPWM 代码 + SVPWM 数值计算（给 αβ 电压算扇区、有效矢量时间 T1/T2、三相占空比、调制比、过调制判定）、Q 格式定点化、MATLAB 导出、多平台适配（STM32/GD32/C2000，死区按定时器寄存器编码）、前馈系数、完整控制器代码生成。当用户说\"生成 SVPWM 代码\"\"这组 αβ 电压占空比多少\"\"调制比超没超\"\"STM32 死区寄存器写多少\"\"Q 格式定点\"\"导出 MATLAB\"\"出 STM32/GD32/C2000 控制器代码\"时使用。不算 PI 参数（用 motor-pid-tuner），不辨识参数（用 motor-identification），不算保护阈值或观测器增益（用 motor-advanced-control）。"
license: "MIT"
metadata:
  author: "fangcun"
  version: "1.2.3"
  display_name: "电机控制代码生成"
  display_name_en: "Motor Control Codegen Suite"
  examples_zh:
  - "αβ 电压 12∠30°，24V 母线占空比多少"
  - "生成 24V 的七段式 SVPWM 代码"
  - "Q 格式定点化怎么算"
---
# 电机控制代码生成

从 `motor-pid-tuner` v1.3.0 拆出的能力模块（2026-12-09）。函数原样抽取，输出经 subprocess 比对与原技能完全一致（svpwm/qformat 实测 equal=True）。

## 30 秒上手

```bash
python scripts/codegen.py --mode svpwm --vbus 24
python scripts/codegen.py --mode qformat --kp 12.57 --ki 3141.6
python scripts/codegen.py --mode code --full --rs 0.1 --ls 1e-4 --j 1e-5 --kt 0.01
python scripts/codegen.py --mode platform --platform-choice stm32 --pwm-freq 20 --deadtime 1000
# C2000：电流采样触发点按电阻拓扑选（默认 zero = TBCTR=0 下管导通中点）
python scripts/codegen.py --mode platform --platform-choice c2000 --pwm-freq 20 --deadtime 1000
python scripts/codegen.py --mode platform --platform-choice c2000 --pwm-freq 20 --c2000-adc-trigger prd
# SVPWM 数值计算：给 αβ 电压 → 扇区 / T1 T2 / 三相占空比 / 调制比 / 过调制判定
python scripts/codegen.py --mode svpwm-calc --valpha=11.996 --vbeta=6.928 --vbus 24
python scripts/codegen.py --mode feedforward --rs 0.1 --ls 1e-4 --psi-f 0.001
python scripts/codegen.py --mode export --kp 12 --ki 300 --rs 0.1 --ls 1e-4 --j 1e-5 --kt 0.01
```

## 模式

| 模式 | 功能 |
|---|---|
| `qformat` | Q 格式定点化（含 C 宏） |
| `export` | MATLAB 格式参数导出 |
| `svpwm` / `svpmw` | 七段式 SVPWM 完整 C 代码 |
| `svpwm-calc` | SVPWM 数值：扇区、TI SVGEN 的 N 值、T1/T2/T0、三相占空比、调制比；`m>1` 只标 UNVERIFIED 不冒充过调制 |
| `platform` | STM32/GD32/C2000 平台代码 |
| `feedforward` | 前馈补偿系数 |
| `code` | 单环 PI 结构体代码 / `--full` 完整控制器 |

## 参数口径

- `--pwm-freq` 单位 **kHz**，传 20000 会被拒绝（20kHz 写 20）。
- `--deadtime` 单位 ns，进入 platform 生成代码：STM32 按 BDTR.DTG 三段式编码（168MHz 下 500ns → DTG=84，不是想当然的 42）；C2000 按 TBCLK 周期数写 DBRED/DBFED；定时器时钟不是默认值时用 `--timer-clk`（MHz）。
- C2000 电流采样触发点用 `--c2000-adc-trigger`：`zero`（默认）= TBCTR=0，下管导通中点，对应双电阻/下管采样；`prd` = TBCTR=TBPRD，上管导通中点，对应三电阻在线或上管采样。模板的 AQ 是 CAU=SET / CAD=CLEAR，高电平以 TBPRD 为中心，选错会采到关断区间。生成代码按 100MHz SYSCLK 写 `PRESCALE=6`（ADCCLK=25MHz），并要求 ADCPWDN 后延时 1ms；均按 TI 文档推导，未在实片验证，结果里标 `DERIVED_FROM_VENDOR_DOCS_NOT_SILICON_TESTED`。
- `svpwm-calc` 的负数参数写成 `--valpha=-4.33`，否则 argparse 会把它当成选项。

## 边界

不算基础 PI 参数——那是 `motor-pid-tuner` 的职责。`code --full` 需要核心参数时会显式调用 `motor-pid-tuner/main.py` 的计算函数（路径可通过 `MOTOR_PID_MAIN` 环境变量覆盖）。

## 来源与验证

函数从 `motor-pid-tuner` v1.3.0 原样抽取到 `scripts/core.py`，零第三方依赖、纯标准库离线。拆分前后输出一致性经 subprocess 实测比对。

## 版本记录

| 版本 | 日期 | 变更 |
|---|---|---|
| 1.2.2 | 2026-12-09 | 修跨技能强依赖：`scripts/codegen.py` 原来在导入时无条件加载兄弟技能 `motor-pid-tuner/main.py`，导致 `qformat` / `svpwm-calc` 这些不用 PID 的模式也被拖崩——单独安装本技能（同级无 motor-pid-tuner）时一执行就抛 importlib 异常。改为 `--full` 专用按需加载，缺失时给出三条可操作指引（同装 / 设 MOTOR_PID_MAIN / 改单环）而非堆栈 |
| 1.2.1 | 2026-12-09 | 修 C2000 平台模板：① 采样触发点注释写 `TBCTR=0 (PRD event)`，实际 `ET_CTR_PRD` 是 TBCTR=TBPRD（上管导通中点），下管电阻采样选它会采到关断区间，改为显式参数 `--c2000-adc-trigger zero|prd`（默认 zero）；② 未配 `PRESCALE`，复位值 0 = SYSCLK/1 = 100MHz，超出数据手册 50MHz 上限，改写 `PRESCALE=6`（ADCCLK=25MHz）；③ `ADCPWDN` 后补 1ms 延时、补 ADC 时钟使能、补结果寄存器提示，改正把 ADC-B 的 SOC0 误标成 SOC1 的注释。`AdcaRegs`/`AdcbRegs` 并用经核对不是缺陷：A/B 是两个独立转换器，同一触发并行采两相；24 项测试 |
| 1.2.0 | 2026-12-09 | 补 `svpwm-calc` 数值入口；修 platform 死区：此前 `--deadtime` 完全不生效、DTG 硬编码 42 且只对应 250ns（注释却写 500ns），现按 RM 三段式编码（权威算例 72MHz/3µs→0xAC、14µs→0xFF）；GD32 DTCFG 按同构假设编码并标 UNVERIFIED；17 项测试 |
| 1.1.1 | 2026-12-09 | 修 CLI 参数绑定错位（platform 多传位置参数、params 缺键） |
