---
name: "embedded-fpga-sim"
description: "RTL 仿真工作台：通用 testbench 骨架（时钟复位/超时看门狗/VCD dump）、常用模块模板（计数器/FIFO 四状态/CDC 打两拍/SPI·UART 收发）、仿真判读要点（X 态传播/复位完整性/状态机非法态）、状态机四件事验法与「仿真过、综合后不一样」12 条预检、Gowin Simulation 注意事项。管综合之前——RTL 功能确认靠仿真，不靠综合后调试。只要 testbench 骨架时直接给；要跑通仿真时编到 iverilog 真跑一遍并给波形判据，不跑就说没跑。不用于：综合与布局布线（属 EDA 工具链，本技能只到 RTL 仿真）、时序收敛结论（用专家包内 embedded-fpga-trees）、板级接线问题（用 embedded-wiring-diagnosis）。"
license: "MIT"
compatibility: "Python 3.10+，仅标准库；仿真需本机安装 Icarus Verilog（iverilog）；不联网、不执行用户代码。"
metadata:
  author: "fangcun"
  version: "1.1.0"
  display_name: "FPGA 仿真工作台"
  display_name_en: "FPGA RTL Simulation Workbench"
  examples_zh:
  - "给我的状态机写个 testbench"
  - "仿真全过，上板行为却不一样"
  - "FIFO 的 tb 怎么写才能测到满和空"
---
# FPGA 仿真工作台（embedded-fpga-sim）

RTL 写完**先仿真确认功能，再跑综合**——三个阶段（仿真查功能 / 综合查可综合性 / PnR 查时序）
各查各的，跳过任何一个都算欠债。本技能管第一阶段。

## 何时使用

- RTL 模块写完 → 骨架起步写 testbench
- FIFO/CDC/串口这类常见模块 → 直接套模板（四状态全覆盖/互质双时钟技巧已内置）
- 回环收不对、分不清是发还是收 → 先跑 `tb_uart_tx.v` 单验发送端（起始位/位序/位宽/停止位/busy 分开断言），再查接收端
- 状态机写完 → 套 `tb_fsm.v`：转移链 + 单拍脉冲 + **非法态 force 注入** + 回收后可重启，四件缺一不算验过
- 仿真全绿但怀疑综合后会变 → 查分册「仿真过、综合后不一样」12 条（initial 初值/latch/阻塞非阻塞/多 bit CDC 等）
- 波形上有 X 态/状态机跑飞 → 按判读要点表定位
- Gowin 仿真器配置（仿真库/VCD 大小/PLL 仿真模型）→ 注意事项节



## 可直接复制的 .v 模板文件

`templates/` 下七个 testbench 文件（tb_fifo.v / tb_cdc.v / tb_counter.v / tb_spi.v / tb_uart.v / tb_uart_tx.v / tb_fsm.v）+ **五个参考 DUT**
（counter.v / fifo.v / spi_slave.v / uart_tx.v+uart_rx.v 收发对 / fsm.v，最小可综合实现）——**开箱即跑，断言驱动**：tb 内置 FAIL/PASS 判定
（回环逐位比对、读回顺序核对），打印 PASS 才算过，不是"跑完没报错"就算过：

```bash
# Icarus Verilog 实测通过（Gowin Simulation 同样适用，把参考 DUT 换成你的模块名）
iverilog -g2012 -o sim.vvp templates/tb_fifo.v templates/fifo.v && vvp sim.vvp
iverilog -g2012 -o sim.vvp templates/tb_counter.v templates/counter.v && vvp sim.vvp
iverilog -g2012 -o sim.vvp templates/tb_spi.v templates/spi_slave.v && vvp sim.vvp
iverilog -g2012 -o sim.vvp templates/tb_uart.v templates/uart_tx.v templates/uart_rx.v && vvp sim.vvp
iverilog -g2012 -o sim.vvp templates/tb_fsm.v templates/fsm.v && vvp sim.vvp
iverilog -g2012 -o sim.vvp templates/tb_uart_tx.v templates/uart_tx.v && vvp sim.vvp  # 只验发送端
iverilog -g2012 -o sim.vvp templates/tb_cdc.v && vvp sim.vvp   # 自带同步器，无需 DUT
```

各文件内置超时看门狗与 VCD dump；参考 DUT 的行为约定（FIFO 满丢弃新写入、计数器 TOP 回零等）
写在各 .v 文件头注释里——换成你的 DUT 时，先确认约定一致再跑断言。
## 常见翻车链（本技能的定位）

```
仿真过了 → 综合出 latch（组合逻辑 if/else 不完整）→ 时序不收敛
   ↑ 本技能管这里
```

## 模板清单

| 模板 | 覆盖判读要点 |
|---|---|
| 通用骨架 | 时钟复位时序、负沿驱动正沿采样、超时看门狗、VCD dump |
| 计数器/分频器 | 复位清零、off-by-one、使能冻结 |
| FIFO | 空读/满写/同时读写/满写不覆盖旧数据——四状态全覆盖 |
| CDC 打两拍 | 两域互质周期技巧、脉宽 ≥ 慢域 2 周期、延迟固定 2 拍——**仅限单比特电平，多 bit 走格雷码/握手/异步 FIFO** |
| SPI 收发 | 采样沿对齐、回环逐位断言（MSB 先出）、全 0/全 1 边界数据 |
| UART 收发 | 起始位半位确认（抗毛刺）、中点采样、LSB 先出、停止位校验（帧错误丢弃）、回环逐字节断言、波特率误差 ≤±2% |
| 状态机 | 转移链逐态断言、单拍脉冲拍数、**非法态 force 注入回收**、回收后可重启；编码选型（binary/one-hot/gray）与 default 兜底 |

## 要判断什么，读哪一册

| 要做的判断 | 读哪一册 |
|---|---|
| 状态机怎么验才算验过、编码怎么选、default 怎么写 | `references/状态机与可综合性预检.md` §一 |
| 仿真全绿但担心综合后不一样：哪些坑仿真天生看不见、怎么规避 | 同上 §二（12 条，按踩坑频率排） |
| 仿真阶段该交付哪四样、什么算"通过" | 同上 §三、§四 |
| testbench 骨架、X 态定位、Gowin 仿真器配置 | `references/testbench模板与仿真判读.md` |

## 边界

本技能只管**综合之前**——功能对不对。

综合之后的事（告警排查、时序收敛、约束审查）不在本技能范围，也不在本仓库范围。

## 版本记录

| 版本 | 日期 | 变更 |
|---|---|---|
| 1.1.0 | 2026-12-02 | 新增状态机模板 `fsm.v`+`tb_fsm.v`（三段式、非法态 force 注入、回收后可重启，含变异测试）与分册《状态机与可综合性预检》（仿真过、综合后不一样的 12 条）；新增 `tb_uart_tx.v` 只验发送端（起始位 / 位序 / 位宽 9.5 bit / 停止位 / busy 分开断言，5 个变异全部被抓）；补上架平台字段与 README 五要素 |
| 1.0.0 | 2026-11-04 | 首发：通用骨架 + 四模块模板（计数器/FIFO/CDC/串口）+ 判读要点表 + Gowin 注意事项 |
