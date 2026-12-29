---
name: "embedded-peripheral-pitfalls"
description: "配置 MCU 外设前对照避坑清单，或排查\"配置看起来都对但就是不工作\"：RCC 时钟使能与顺序、GPIO 复用/开漏/上拉寄存器模式、EXTI 与 NVIC 中断（标志清除/优先级分组）、定时器（ARR/PSC/PWM 频率/死区）、ADC（采样时间/校准/序列）、DMA（循环模式/地址自增/宽度/标志清除/请求映射）、UART 波特率、I2C（上拉/时钟拉伸/地址）、SPI（CPOL/CPHA/片选/溢出）、CAN（位时序/过滤器/终端电阻）、低功耗（唤醒/待机）、看门狗（喂狗/窗口/调试冻结）、USB（HSI48 时钟/上拉软断开/端点缓冲对齐/CDC 驱动）、片上 Flash 擦写、RTC（时钟源/写保护/首次上电判定）、DAC/CRC/MPU、调试与链接（semihosting/SWO/DBGMCU/VTOR/栈堆/段溢出）、以太网（RMII 时钟/MDIO/cache/lwIP 内存）、SD 卡、C 代码、Modbus、1-Wire 传感器总线。25 类外设 148 个坑，每坑=症状+对策。Use when tuning peripheral configs or init pitfalls. 与 verify 分工：核验具体某条寄存器赋值语句是否写对（如整寄存器直写把保留位写成 1 的代码核验、缺开时钟代码核查）用 embedded-register-verify；本库查配置外设有什么坑、ADC 采样时间怎么选、低功耗唤醒后外设异常与配置语义陷阱。配置前问某个外设有什么坑时直接给清单；要审一整份初始化代码时逐外设对照，标出必改项与依据。不用于：外部电平不匹配/接线是否接错类硬件连接排障（用 embedded-wiring-diagnosis）、故障已发生要定位根因（用 embedded-debug-trees）、寄存器事实查询（用 embedded-register-lookup）。；有逻辑分析仪波形要解码用 embedded-waveform-decode、共享变量/ISR 静态代码审查（用 embedded-code-reviewer）、FOC/电机不转（用 embedded-foc-diagnose）、PCB 布局布线（用 hw-pcb-review）、现成驱动模板（用 embedded-driver-templates）、生成初始化代码（用 embedded-code-gener…"
license: "MIT"
compatibility: "Python 3.10+，仅标准库，离线运行；不联网、不执行用户代码。"
metadata:
  author: "fangcun"
  version: "1.3.2"
  display_name: "MCU 外设配置避坑清单"
  display_name_en: "MCU Peripheral Configuration Pitfalls"
  examples_zh: "定时器 PWM 输出频率不对；ADC 采出来一直是 0；DMA 串口只收到一次数据"
---
# 嵌入式外设配置巡检器

给 AI 编程助手用的配置避坑知识库：二十五类外设的实战坑位，**每个坑=症状+对策**，配置类问题先对清单再回答，命中直接给解法不从头推导。

## 何时使用

- 配置某个外设前，先查有没有已知坑
- 初始化代码写完，对照坑清单自查
- "配置看起来都对但就是不工作"——按坑清单逐项排查
- AI 生成代码的配置复查（与 embedded-register-verify 互补：verify 查寄存器写入合法性，本库查配置语义陷阱）

## 何时不用

- 故障已发生要定位根因 → 用 embedded-debug-trees（决策树）
- 查寄存器定义/复位值 → 用 embedded-register-lookup
- 电机专属配置（相电流注入采样/死区与 SVPWM 配合）→ 电机控制域
- 纯代码生成 → 代码生成类工具

## 命令

```bash
python scripts/pitfalls.py search "I2C 上拉"            # 按外设/症状关键词检索
python scripts/pitfalls.py search "SPI CPOL"            # 检索特定配置项
python scripts/pitfalls.py search "唤醒" --category pwr  # 限定在某类别内检索
python scripts/pitfalls.py show i2c                     # 展示某外设全部坑位
python scripts/pitfalls.py show adc
python scripts/pitfalls.py list                          # 列出全部外设类别
python scripts/pitfalls.py rule                          # 输出通用配置口诀
python scripts/pitfalls.py demo                          # 自检：加载 + 检索探针
```

- 任何命令支持 `--format json`（Agent/脚本处理用）。
- `search` 支持中英文（"上拉"“开漏"“采样时间"“cache"），中文整句也能检索（节点关键词反向匹配 + bigram 兜底），返回坑位与对策；命中带"下一步"的坑位会给出姊妹技能命令（如时序用 embedded-timing-calc）。
- `show` 输出某外设的完整坑表（Markdown 表格，可直接贴报告）。
- `rule` 输出配置口诀："使能时钟 → 配 GPIO → 配外设 → 配中断/NVIC → 使能外设"，顺序不能乱。
- 检索不到明说 `E_NOT_FOUND`——不编造坑位。

## 覆盖的外设类别

RCC/时钟、GPIO、EXTI/NVIC 中断、定时器、ADC、DMA、USART、I2C、SPI、**I2S/SAI（音频）**、**QSPI/OSPI（外部 Flash）**、CAN/FDCAN、低功耗 PWR、看门狗 IWDG/WWDG、USB、片上 Flash、RTC、DAC、**COMP/OPAMP（模拟）**、CRC、MPU、调试 DBGMCU/SWO、链接脚本、以太网 ETH、SD/MMC、C 语言、Modbus、1-Wire 传感器总线。

## 覆盖边界（终态）

**二十五类外设 / 148 个坑位**：adc(9) c(7) can(6) crc(4) dac(4) dbg(5) dma(8) eth(5) exti(6) flash(6) gpio(6) i2c(7) link(6) modbus(5) mpu(5) pwr(6) rcc(6) rtc(5) sd(5) sensor-bus(5) spi(5) tim(9) uart(8) usb(6) wdg(4)。

**覆盖范围**：配置语义陷阱（寄存器写对了但外设不工作/结果不对），按"类别 → 症状 → 对策"组织。

**不覆盖（明确非目标）**：
- 故障已发生要定位根因 → `embedded-debug-trees`
- 寄存器事实查询（复位值/位定义）→ `embedded-register-lookup`
- 寄存器写入合法性核验 → `embedded-register-verify`
- 时序/数值计算 → `embedded-timing-calc`
- 电机专属配置本体（相电流采样/死区与 SVPWM/SVPWM 编排）→ 电机控制领域
- 处理器架构/内核机制、编译选项全面 JIT 调优 → 非外设配置语义

未知配置问题不编造坑位；检索不到明说并给出相邻类别。

## 与姊妹技能的分工

| 场景 | 用谁 |
|---|---|
| 写配置代码前自查坑 | 本技能 |
| 故障已发生，定位根因 | embedded-debug-trees |
| 查寄存器事实 | embedded-register-lookup |
| 核验寄存器写入合法性 | embedded-register-verify |

详细坑表见 `references/pitfalls.md`（由 assets/pitfalls.json 自动生成，与检索数据同源）。

## 能力边界

- **明确不做**：不替代现场测量与真实接线排障，不直接修改用户固件；未收录的新型外设或芯片勘误不在本清单覆盖内。
- **已知限制**：条目基于已知 MCU 外设配置经验，具体适用性随芯片系列与 HAL 库版本变化；避坑提示为配置前参考，故障已发生须配合故障决策树定位。
- **证据强度**：166 坑 28 类清单规模经脚本核验 [实测]，各坑条目主要来自实战经验整理 [自述]/[基线]；未经第三方审核，不宣称已审核。

## Gotchas（踩坑实录）

> 以下条目来自本技能真实测试断言、报错分支与已记录踩坑（标注对应测试文件可追溯）；标「待积累」的条目为当前尚无现场失败样本记录的部分，不虚编。

- **失效**：检索外设坑位没命中（返回 `E_NOT_FOUND`）就把相近外设/型号的坑硬套上去，或者把「库里没收录」理解成「该外设没坑」（`test_search_miss_is_explicit` 锁定显式未命中）  
  **绕法**：未命中就明确告知未收录，先确认芯片系列与外设具体型号（不同 MCU 系列同名外设行为不同），未收录项回芯片参考手册核对（`tests/test_pitfalls.py`）。
- **失效**：只引用坑位标题不看症状与绕法配对，或凭记忆改写坑位 ID（测试断言全部坑位 ID 全局唯一且每条都有症状与绕法）  
  **绕法**：按类别展示输出该类全部坑位原文，按坑位 ID 与原始现象描述对照引用，不凭印象编号。
- **失效**：拿配置前避坑清单去解决已经发生的现场 HardFault/通信死锁，顺序颠倒（坑位清单定位是配置前参考，不替代接线与故障树定位）  
  **绕法**：故障已发生时先用接线排障与故障决策树取证定位，再回到本清单核对配置项是否踩了对应坑。

## 版本记录

| 版本 | 日期 | 变更 |
|---|---|---|
| 1.3.0 | 2026-12-02 | 新增 3 类 18 条：I2S/SAI（MCLK 缺失、主从配反、数据格式差一位就乱、位宽通道、DMA 断音）、QSPI/OSPI（QE 位没开、>16MB 未切 4 字节地址、dummy cycles 不足、XIP 配置不全）、COMP/OPAMP（无迟滞、轨到轨输入范围、失调），共 28 类 166 条；补 README 与上架平台字段 |
