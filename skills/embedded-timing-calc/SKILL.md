---
name: "embedded-timing-calc"
description: "嵌入式时序计算器：凡问\"该填多少/是多少/选多大/误差多少/几位分辨率/多久\"的具体数字，先跑本工具算，不要心算——UART 波特率与 BRR、定时器 PWM 分频（PSC/ARR 互算）、I2C 上拉电阻、CAN 位时序与采样点、ADC 源阻抗、RC 滤波、SPI 分频、采样定理、I2C 总线耗时、死区占比，以及 USB 48M 时钟链、传感器 LSB、RTC 走时、电池续航、Modbus 帧间隔、Flash 擦写寿命、WS2812/舵机/步进、看门狗、PLL/分压/NTC，外加 FPGA 专属（UART 分频误差、时序 slack 与 Fmax、PWM 位深），以及**时钟树整链**（晶振+目标主频 → PLL/总线分频/Flash 等待周期，支持 STM32F103/F407/G431/G474/L431/F072、H5/H7/U5/U0 反推与 RCC 代码生成，以及 F429/F427/F437/F439 独立 180 MHz 时钟表（VDD 默认 2.7–3.6V，出处见芯片表 sources）。一次算出并回显公式、判定合法性与依据，全离线。Use when any concrete number is asked - UART BRR, timer prescaler, I2C pull-up resistor, CAN bit timing, ADC source impedance, RC filter cutoff, SPI divider, USB 48MHz clock chain, sensor LSB, RTC drift, battery life, flash wear, Modbus frame gap, WS2812/servo/stepper, FPGA clock divider or timing slack, or a full MCU clock tree (PLL, AHB/APB limits, flash wait states). 关键词：波特率计算、该填多少、分频、上拉电阻选多大、采样点、位时序、源阻抗、截止频率、slack、USB 48M、传感器 LSB、RTC 走时、电池续航、Modbus、Flash 寿命、WS2812、舵机、步进、timing calc、时钟树、主频、PLL 配置、APB 超频、Flash 等待周期。…"
license: "MIT"
compatibility: "Python 3.10+，仅标准库，离线运行；不联网、不执行用户代码。"
metadata:
  author: "fangcun"
  version: "1.1.4"
  display_name: "嵌入式时序计算器"
  display_name_en: "Embedded Timing Calculator"
  examples_zh:
  - "72MHz 下 115200 波特率 BRR 填多少"
  - "I2C 400k 用多大上拉电阻"
  - "3.7V 2000mAh 电池能撑多久"
---
# 嵌入式时序计算器

给 AI 编程助手用的一次到位时序计算：**输入参数 → 结果 + 公式回显 + 合法性判定（带依据）**，翻手册加手算加验算的十分钟压成十秒，错了直接说为什么错。

## 何时使用

- 配 UART：主频/波特率 → BRR、实际波特率、误差判定（<2% 才可用）
- 配定时器 PWM：PCLK 与目标频率 ↔ PSC/ARR 互算（反向给多组推荐）
- 配 I2C：总线电容/速率等级 → 上拉电阻上下限与推荐值（std/fast/Fm+ 同用 Rp_max=tr/(0.8473×Cb)；**Hs-mode 为电流源上拉，本工具不支持、抛 E_UNSUPPORTED**，需按 UM10204 Hs-mode 章节人工核对）
- 配 CAN：位时钟与波特率 → TQ 段分配、采样点位置（检查 75-87.5%）
- 配 ADC 前端：采样周期/精度 → 最大源阻抗；RC 抗混叠截止频率
- 配 SPI：分频表与实际频率
- 配时钟树：晶振 + 目标主频 → PLL 整链、AHB/APB 上限、Flash 等待周期；支持 CubeMX `.ioc` 对拍与 RCC 代码生成
- USB/RTC/续航/寿命：USB 48M 推导链、RTC 日走时、电池续航、Flash 擦写寿命、Modbus 3.5 字符、WS2812/舵机/步进、看门狗超时、PLL/分压/NTC
- 传感器链路：采样定理检查（fs vs 信号带宽）、I2C 总线传输耗时、LSB 换算
- FPGA：UART 整数分频误差、静态时序 slack 与 Fmax、PWM 位深
- 功率级：死区时间占开关周期比（电机深水区提示转电机专家）

## 何时不用

- 故障已发生要定位根因 → embedded-debug-trees
- 配置为什么错的坑位解释 → embedded-peripheral-pitfalls
- 查寄存器定义/复位值 → embedded-register-lookup
- 核验寄存器写入代码 → embedded-register-verify

## 命令

```bash
python scripts/timing.py uart --pclk 72000000 --baud 115200
python scripts/timing.py uart --pclk 72000000 --baud 921600 --os 8
python scripts/timing.py timer --pclk 72000000 --freq 1000        # 反向：推荐 PSC/ARR
python scripts/timing.py timer --pclk 72000000 --psc 71 --arr 999 # 正向：算频率
python scripts/timing.py i2c-rp --bus fast --cb 100               # 上拉电阻（pF）
python scripts/timing.py can-bit --clk 42000000 --baud 500000 --sp 87.5
python scripts/timing.py adc-rad --ts 47 --fadc 42000000 --nbits 12
python scripts/timing.py rc --r 1000 --c 100e-9                   # 截止频率
python scripts/timing.py rc --fc 1590 --c 100e-9                  # 反推电阻
python scripts/timing.py spi --fclk 84000000 --div 8
python scripts/timing.py nyquist --fs 1000 --fbw 100              # 采样定理检查
python scripts/timing.py i2c-time --bus std --bytes 6
python scripts/timing.py deadtime --fsw 20000 --dt 500e-9
python scripts/timing.py fpga-uart --clk 50000000 --baud 115200
python scripts/timing.py fpga-slack --tclk 10 --tco 2.5 --tlogic 3.2 --troute 3.1 --tsu 0.8
python scripts/timing.py fpga-pwm --clk 50000000 --fpwm 20000
python scripts/timing.py wdg --clk 40000 --presc 256 --reload 625
python scripts/timing.py pll --clkin 8000000 --m 4 --n 80 --p 2
python scripts/timing.py clock --chip STM32F407 --xtal 8000000 --target 168000000 --usb
python scripts/timing.py clock --ioc board.ioc --target 168000000   # 与 CubeMX 对拍
python scripts/timing.py clock --chip STM32F407 --xtal 8000000 --target 168000000 --codegen rcc.c
python scripts/timing.py divider --vin 12 --vout 3.3
python scripts/timing.py ntc --r25 10000 --beta 3950 --temp 50
python scripts/timing.py rc-settle --r 10000 --c 100e-9 --nbits 10
python scripts/timing.py ppm --base 8000000 --ppm 20
python scripts/timing.py fpga-i2c --clk 50 --clk-div 250 --rate 100000
python scripts/timing.py fpga-debounce --clk 50000000 --ms 20
python scripts/timing.py fpga-cdc
python scripts/timing.py fpga-fifo --tx-bps 115200 --read-bps 230400 --burst 64 --depth 128
python scripts/timing.py list
python scripts/timing.py demo                                     # 自检：已知答案回归
```

- 全部计算器统一输出：**结果 → 公式 → 判定 → 依据**；不合法直接说超限原因。
- 判定阈值（波特率误差 2%、CAN 采样点 75-87.5%、I2C 上升时间等）与来源见 `assets/thresholds.json`，每条带 source 字段。
- 公式与推导见 `references/formulas.md`。
- `--format json` 输出结构化结果给 Agent 解析。

## 覆盖面（44 个计算器）

| 类别 | 计算器 |
|---|---|
| MCU 串口/时钟 | uart、timer、spi、spi-time（传输耗时）、pll（VCO 窗判定）、**clock（时钟树整链：PLL/总线/Flash 等待）**、ppm（晶振漂移对波特率影响）、usb-clk（48M 推导链）、esp32-clk（APB 80M）、rp2040-uart（IBRD 16 位+FBRD 6 位）、rc-settle（建立时间） |
| 总线/协议 | i2c-rp、i2c-time、can-bit、modbus-silence（3.5 字符帧间隔）、serial-baud（模块默认波特率速查） |
| 模拟前端/传感器 | adc-rad、rc、rc-settle（建立时间）、nyquist、divider（分压电阻 E24 推荐）、ntc（Beta 公式测温）、sensor-lsb（分辨率换算）、pwm-dim（调光分辨率）、ws2812（高/低电平脉宽检查） |
| 功率级/机电 | deadtime（电机深水区转电机专家）、servo（舵机脉宽↔角度）、stepper（步进脉宽/转速） |
| 防护/寿命 | wdg（看门狗超时+喂狗纪律）、flash-wear（擦写寿命+页轮换）、battery（续航估算 8 折） |
| 时钟精度 | rtc-drift（32.768k 晶振日走时）、ppm、**xtal-load**（晶振负载电容 CL1/CL2 匹配） |
| 电源/热 | **ldo-thermal**（LDO 结温与散热判定）、**ota-time**（升级耗时分解：传输+擦除+写入） |
| 接口电气 | **rs485-term**（终端与失效安全偏置）、**adc-sample**（采样时间 vs 源阻抗）、**opamp-bw**（增益带宽积→闭环带宽） |
| FPGA | fpga-uart、fpga-slack、fpga-pwm、fpga-i2c（行为级 SCL）、fpga-debounce（消抖）、fpga-cdc（跨时钟域检查单）、fpga-fifo（溢出检查） |


## 按问题选计算器（先定位再查参数）

44 个计算器按"你要回答什么问题"分组。主文档只到"用哪个"，参数直接 `python scripts/timing.py <名字> --help`。

| 你在回答什么问题 | 用哪个 | 典型判据 |
|---|---|---|
| 这个波特率配得出吗、误差多少 | `uart` / `serial-baud` / `rp2040-uart` | BRR 定点误差 |
| 这个频点 PSC/ARR 怎么填 | `timer` | 误差升序前 5 组 |
| SPI 时钟从 72M 分频得出来吗 | `spi` | 必须 2^n 分频 |
| PLL 会不会超出 VCO 窗口 | `pll` | VCO 上下限 |
| 整棵时钟树怎么配、APB 会不会超频 | **`clock`** | 逐项上限 + Flash 等待 |
| 晶振外接电容选多大 | **`xtal-load`** | 偏差 ≤10% |
| I2C 上拉选多少、走线能挂几个 | `i2c-rp` / `i2c-time` | bus 电容上限 |
| CAN 位时序怎么分 | `can-bit` | 采样点 87.5% |
| Modbus 帧间隔多少 | `modbus-silence` | 3.5 字符 |
| RS485 终端和偏置怎么加 | **`rs485-term`** | Vab ≥200mV |
| 分压电阻选什么 | `divider` | E24 标准值 |
| ADC 采样时间够不够 | **`adc-sample`** | ts ≥ (Radc+Rsrc)×Cs×ln(2^(n+2)) |
| ADC 最大源阻抗多少 | `adc-rad` | 采样电容建立 |
| 运放接成 10 倍还有多少带宽 | **`opamp-bw`** | GBW/A_cl |
| 滤波 RC 截止/建立时间 | `rc` / `rc-settle` | 建立到 ½LSB |
| NTC 在某温度阻值 | `ntc` | B 值公式 |
| 采样率够不够 | `nyquist` | ≥2×，工程 5-10× |
| 电机死区设多少 | `deadtime` | 占周期比例 |
| 看门狗超时怎么设 | `wdg` | 喂狗周期 < 超时 |
| Flash 能写几年 | `flash-wear` | 擦写次数/轮换页 |
| 电池能撑几天 | `battery` | 含 8 折降额 |
| RTC 一天差几秒 | `rtc-drift` | ppm×86400 |
| 32.768k 准不准 | `ppm` | 秒/天 |
| LDO 会不会烧 | **`ldo-thermal`** | Tj <105°C |
| OTA 升级要多久 | **`ota-time`** | ≤30s 或喂狗 |
| 舵机/步进/Ws2812 时序 | `servo` / `stepper` / `ws2812` | 脉宽/位时序 |
| PWM 分辨率够不够 | `pwm-dim` | 位深 |
| FPGA 侧时序/CDC/FIFO | `fpga-*` 系列 | 建立余量/亚稳态 |

**加粗的是 2026-12-02 新增**，补的都是"板子上天天要算但原来没处算"的：晶振电容、LDO 热、采样建立、485 偏置、运放带宽、OTA 耗时。

## 三条使用纪律

1. **参数单位写死**：`--pclk` 是 Hz 不是 MHz，`--iout` 是 A 不是 mA。传错单位工具会拒绝而不是算个错数（`E_UNIT`）。
2. **算完必须给判据**：只说"PSC=71,ARR=999"没有意义，要说"误差 0.01%，可用"或"误差 3%，换一组"。
3. **算不出的明说算不出**：如 I2C Hs-mode 是电流源上拉，工具直接抛 `E_UNSUPPORTED`，不要自己套公式硬给一个数。

## 真实场景示例（一条命令出全答案）

```bash
# 板子 42M 时钟跑 CAN 500k，位时序怎么配？
python scripts/timing.py can-bit --clk 42000000 --baud 500000 --sp 87.5
# 传感器 12V 供电采 ADC，分压到 3.3V 电阻怎么选？
python scripts/timing.py divider --vin 12 --vout 3.3
# NTC 10k B3950 在 50°C 阻值多少（配分压采样）？
python scripts/timing.py ntc --r25 10000 --beta 3950 --temp 50
```

## 真实工程验证（2026-12-02）

本机 **616 个真实 CubeMX `.ioc`** 全量跑过：

| 结果 | 数量 | 说明 |
|---|---:|---|
| 通过 | **614** | F103/F407/F405/G431/G474/L431/F072/H563/H503/H533/H573/H5E5/H5F5/H553/H743/H723/U5A5/U083 |
| 明确拒绝 | 2 | 旧版 ST MCU 配置 XML（不是 CubeMX `.ioc`，没有 Mcu.Name/RCC 段） |
| 工具问题 | 0 | 1 个文件因 Windows 权限偶发拒绝访问，复制后同样通过 |

覆盖芯片：H5（148+96+48+49+39+38+23）、G431（72）、F407（31）、H743/H723（24）、G474（11）、U083（11）、U5A5（11）、F103（10）、F072/L431（各 1）。

**边界**：全部 18 族都支持反推；H5/H7/U5/U0 的 RCC 代码生成按 ST 官方 HAL 头文件与 Cube 例程的字段生成（H5 `RCC_PLL1_SOURCE_HSE`/`RCC_PLL1_VCIRANGE_x`、H7 `RCC_PLL1VCIRANGE_x`/`RCC_PLL1VCOWIDE`、U5 `RCC_PLLMBOOST_DIV1`/`RCC_PLLVCIRANGE_x`、U0 `RCC_PLLM_DIVx`/`RCC_PLLP_DIVx`），并已用 Keil armclang + 官方 HAL 头文件在 H5（H563）/H7（H723）/U5（U5A5）/U0（U083）上编译通过（0 error）；H7 的 ClockType 已按 HAL 修正为 D1PCLK1/D3PCLK1。Flash 表按 VOS0/Range1 最高性能档，其他电压档需查 RM。
- H5/H7/U5 的 USB 走 HSI48/PLL3，不走主 PLL Q，工具会跳过并说明。

真实 CubeMX 的形态：`PLLM=RCC_PLLM_DIV3`、默认走 HSI、常省略 PLLP/PLLQ/HSE_VALUE；H7 只有 `VCOInput1/VCO1Output`；U5 的 SYSCLK 走 PLL1R 而不是 PLL1P；LL 例程可能用 HSI/CSI 直接做 SYSCLK（PLL 配了但没用）。工具已按这些形态处理。

## 版本记录

> **版本号按发布批次编号**（2026-12-09 归一）。一个待发布批次 = 一个版本号，档次取批次内最高语义级别：
> MAJOR 能力边界变化 / MINOR 新增可独立使用入口 / PATCH 修 bug 与文案 / 纯内部重构不升版。
> 此前按每次改动机械递增（patch 到 10），未上传的编号已重排；旧号只作历史索引，见下方「原编号」。

| 版本 | 日期 | 档次 | 本批次摘要 |
|---|---|---|---|
| 1.1.4 | 2026-12-09 | PATCH | **跨平台基线校正，无功能变化**：原 1.1.0 低于线上已发版本（SkillHub 1.1.3 / ClawHub 1.1.2），平台拒收倒退版本，故上调至 1.1.4；未改任何功能 |
| 1.1.0 | 2026-12-02 ~ 12-09 | MINOR | 新增 `clock` 子命令（晶振+目标主频 → PLL 整链/总线/Flash 等待）与 RCC 代码生成；芯片表扩到 18 族；`.ioc` 校验补 VCO 窗与 Flash 等待档；H5/H7/U5/U0 打开反推求解；计算器 37→43；F429 180MHz 过驱与 H7 480/550 打开 |
| 1.0.0 | 2026-11-13 | — | 首发基线（线上实际：SkillHub 1.1.3 / ClawHub 1.1.2） |

### 1.1.0 明细（原编号 1.2.0–1.4.10 已作废，按时间倒序）

| 原编号 | 日期 | 变更 |
|---|---|---|
| 1.4.10 | 2026-12-09 | 路由描述加固：与 `embedded-register-lookup` / `embedded-register-verify` 的边界重写，公平复测 8/11。**此前只升版本未留记录，本次补齐** |
| 1.4.9 | 2026-12-03 | H7 480/550 MHz 打开：H743/H750 的 PLL1 wide VCO 上限按 DS12110 Table 147 改为 960 MHz（RM0433 的 836 为旧值），480 MHz = VCO 960/P2；H72x/H73x 的 PLL1P 允许 P=1（HAL 头文件脚注），550 MHz = VCO 550/P1；H723 AHB 275/APB 137.5、Flash VOS0 3 WS（RM0468 Table 16）。H743 480 与 H723 550 生成代码用 armclang + 官方 HAL 编译 0 error |
| 1.4.8 | 2026-12-03 | 时钟树代码生成真编译复核：Keil armclang + 官方 HAL 头文件，H5（H563）/H7（H723）/U5（U5A5）/U0（U083）四族 0 error。修出 H7 真实 bug：HAL 没有 `RCC_CLOCKTYPE_PCLK3/PCLK4`，APB3/APB4 实为 `RCC_CLOCKTYPE_D1PCLK1/D3PCLK1`；新增 H7 ClockType 回归。U5/U0 用官方 STM32CubeU5/U0 稀疏克隆的 HAL 头编译验证。 |
| 1.4.7 | 2026-12-03 | F429 族 180 MHz 的 RCC 生成按 RM0090 Rev 22 §5.1.4 写入 Scale 1 + `HAL_PWREx_EnableOverDrive`（ODEN/ODRDY、ODSWEN/ODSWRDY）；168 MHz 及以下不写过驱。Flash 等待多电压档进入求解器：F429 用 Table 12 四档，F407 用 Table 11 四档且不改 168 MHz/APB 42/84；未给 VDD 时默认 2.7–3.6 V 并告警。1.8–2.1 V 无过驱，F429 目标 180 MHz 回落到 168 MHz。 |
| 1.4.6 | 2026-12-03 | F429/F427/F437/F439 从 F407 表拆出独立 180 MHz 时钟表（AHB 180、APB1 45、APB2 90，2.7–3.6 V 时 180 MHz 为 5 WS）；F405/F407 仍为 168 MHz / APB 42/84 |
| 1.4.5 | 2026-12-03 | H5/H7/U5/U0 的 RCC 代码生成实现：字段按 ST 官方 HAL 头文件（stm32h5xx/h7xx/u5xx/u0xx_hal_rcc.h）与 Cube 例程核对——H5 `RCC_PLL1_SOURCE_HSE`/`RCC_PLL1_VCIRANGE_x`/`RCC_PLL1_VCORANGE_WIDE`、H7 `RCC_PLL1VCIRANGE_x`/`RCC_PLL1VCOWIDE`/`SYSCLKDivider`/APB3-4、U5 `RCC_PLLMBOOST_DIV1`/`RCC_PLLVCIRANGE_x`、U0 `RCC_PLLM_DIVx`/`RCC_PLLP_DIVx`；新增四家族 codegen 回归 |
| 1.4.4 | 2026-12-03 | 打开 U5/U0 反推：U5 按 RM0456 的 PLL1R 模型（M 1–16、N 4–512、P/Q 1–128、R 1 或偶数 2–128，16M→160M 命中）；U0 按 RM0503 的 PLLP 模型（M 1–8、N 4–127、P 2–32，16M→56M 命中）。18 族全部支持反推；H5/H7/U5/U0 的 RCC 代码生成仍明确不实现 |
| 1.4.3 | 2026-12-03 | H5/H7 打开反推求解：按 RM 的 PLL 范围（M 1–63、N 4–512、P 2–128 偶数、Q/R 1–128）新增通用求解器；H5 8M→250M、H7 25M→400M 精确命中。H5/H7 的 RCC 代码生成明确不实现（字段与 G4/F4 不同）；U5/U0 仍只做 `.ioc` 校验 |
| 1.4.2 | 2026-12-02 | 按 RM 补齐 Flash 等待周期表：H5 VOS0 0–5WS@250、H7 VOS0 0–4WS@240、G4 Range1 boost 0–4WS@170、U5 Range1 0WS@160、U083 Range1 0–2WS@56、L431 Range1 0–4WS@80；`.ioc` 校验现在同时查 VCO 与 Flash 等待。真实 616 个 `.ioc` 仍 614 通过、2 个旧 XML 拒绝 |
| 1.4.1 | 2026-12-02 | 按 ST 数据手册补齐 VCO 窗：H5 128–560（DS14258 Table 48）、H7 192–836（DS12110 Table 40）、U5 128–544（DS13543 Table 79）、U0 96–344（DS14463 Table 56）；G474/L431 96–344 交叉核对。`.ioc` 现在会拒绝 VCO 越界；Flash 等待周期仍待 RM，反推仍返回 E_SOLVE_UNSUPPORTED |
| 1.4.0 | 2026-12-02 | 芯片表扩到 18 族：新增 H563/H503/H533/H573/H5E5/H5F5/H553、H743、H723、U5A5、U083、G474、L431、F072；H5/H7/U5/U0 先支持 `.ioc` 校验；支持 H7 的 VCOInput1/VCO1Output、U5 的 PLL1R、非 PLL 的 HSI/CSI SYSCLK；真实 616 个 `.ioc` 全量验证 614 通过、2 个旧 XML 明确拒绝 |
| 1.3.0 | 2026-12-02 | 新增 `clock` 子命令：晶振+目标主频 → PLL 整链/总线/Flash 等待，首批 F103/F407/G431；支持 `.ioc` 对拍与 RCC 代码生成 |
| 1.2.0 | 2026-12-02 | 新增 6 个计算器（37→43）：晶振负载电容、LDO 结温、ADC 采样建立、RS485 终端与偏置、运放闭环带宽、OTA 耗时分解，各带公式、单位护栏与 FAIL 判据，demo 回归 39→45；补 README 与上架平台字段 |
