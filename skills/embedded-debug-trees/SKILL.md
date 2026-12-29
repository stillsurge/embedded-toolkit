---
name: "embedded-debug-trees"
description: "排查 MCU 硬件/固件故障时使用：程序跑飞、HardFault、死机复位、总线错误；串口/UART/I2C/SPI/CAN 通信不通、超时、乱码；DMA 丢数据、只收一次、数据错位、偶发损坏；RTOS 任务不跑、卡死死锁、中断优先级问题；上电起不来、Bootloader 跳转异常、莫名周期复位；CAN/CAN-FD 通信不通、错误帧、发不出去、bus-off；USB 识别不到/枚举失败/虚拟串口不弹；Flash 写不进/擦除失败/选项字节读保护；RTC 走时不准/掉电重置；LCD 全黑白屏/花屏/触摸；低功耗睡死叫不醒、唤醒后外设异常。十一棵排障决策树、74 个节点，每步先给证据采集动作（回读寄存器/示波器/故障快照）再下判断，附按实战经验排序的高频根因。其中 dma/hardfault/comm/rtos/boot 五棵共 32 个节点已结构化：每个节点带 evidence（取证步骤）、decision（if/then/else）与 tool（该调哪个工具），不再只是自然语言。Use when debugging MCU crashes, bus faults, I2C/SPI/UART failures, DMA data loss, RTOS deadlocks, CAN/CAN-FD failures, USB/Flash/RTC/Display issues, boot failures, low-power wake issues. 检索不到明说，不编造决策路径。只描述现象时按树走到底给最可能根因；要定位到具体代码时逐步给取证动作，取证不足就明说判不出，不用「常见原因」糊过去。不用于：寄存器事实查询（用 embedded-register-lookup）、寄存器写入核验（用 embedded-register-verify）、配置语义坑（用 embedded-peripheral-pitfalls）、电机行为故障（电机控制域）、FPGA/RTL 排障（不在本库范围）。；不用于：OTA 升级/防砖（用 embedded-ota-toolkit）、FPGA/Verilog testbench（用 embedded-fpga-sim）、ISR 里调 HAL_Delay 或共享变量 volatile 这类静态审查（用 embedded-code-reviewer）。"
license: "MIT"
compatibility: "Python 3.10+，仅标准库，离线运行；不联网、不执行用户代码。"
metadata:
  author: "fangcun"
  version: "1.4.6"
  display_name: "MCU 故障排查决策树"
  display_name_en: "MCU Fault Diagnosis Trees"
  examples_zh: "板子上电就复位，反复重启；I2C 读不到从机，返回超时；低功耗模式睡着之后叫不醒"
---
# 嵌入式故障诊断器

给 AI 编程助手用的排障知识库：十一棵决策树、74 个节点覆盖嵌入式软件最高频的故障面（跑飞/不通/丢数据/卡死/起不来/CAN/USB/Flash/RTC/LCD/低功耗），**每步都要求先取证据再下判断**，杜绝"直接开药"。

## 何时使用

- 代码跑飞 / HardFault / 死机复位
- I2C/SPI/UART 链路不通、超时、乱码
- DMA 丢数据、只收一次、数据错位
- RTOS 任务不跑、偶发死锁、中断优先级坑
- CAN/CAN-FD 通信不通、错误帧、发不出去、bus-off
- USB 识别不到、枚举失败、设备管理器感叹号/错误43、虚拟串口不弹、传输丢字节
- Flash 写不进、整页擦除失败、写完读回旧值、选项字节读保护
- RTC 走时不准、掉电时间重置、备份域丢配置、唤醒定时器
- LCD 全黑全白、花屏、刷新撕裂、触摸坐标偏移
- 上电起不来、卡在时钟配置、Bootloader 跳转后异常
- 低功耗睡死叫不醒、唤醒后外设乱码、进不了停机模式

## 何时不用

- 想查某寄存器的定义/复位值 → 用 embedded-register-lookup
- 想核验寄存器写入代码对不对 → 用 embedded-register-verify
- 配置语义的坑（上拉/采样时间/CPOL）还没踩到故障 → 用 embedded-peripheral-pitfalls
- 电机不转/抖动/过流等行为故障 → 电机控制领域（另有专家）
- 时序计算 → 用 embedded-timing-calc

## 命令

```bash
python scripts/trees.py search "DMA 丢数据"          # 按症状关键词检索命中决策树节点
python scripts/trees.py search "HardFault CFSR"      # 多关键词 AND 检索
python scripts/trees.py search "乱码" --tree comm    # 限定在某棵树内检索
python scripts/trees.py show hardfault               # 展示整棵决策树
python scripts/trees.py show dma
python scripts/trees.py show comm
python scripts/trees.py show can
python scripts/trees.py show rtos
python scripts/trees.py show boot
python scripts/trees.py show pwr
python scripts/trees.py show usb
python scripts/trees.py show flash
python scripts/trees.py show rtc
python scripts/trees.py show display
python scripts/trees.py list                          # 列出全部决策树
python scripts/trees.py rootcauses hardfault          # 某类故障的高频根因（按实战经验排序）
python scripts/trees.py demo                          # 自检：知识库加载 + 检索探针
```

- 任何命令支持 `--format json`（Agent/脚本处理用）。
- `search` 支持中英文症状词（"死机"“crash"“乱码"“丢帧"），返回命中的节点路径与下一步动作；中文整句也能检索（节点关键词反向匹配 + bigram 兜底）。
- `show` 输出完整决策树（判定分支→证据动作→根因），Markdown 格式可直接贴报告。
- 检索不到就明说 `E_NOT_FOUND`，并列出最接近的节点——**不编造不存在的决策路径**。

## 决策树总目录

| 树 | 覆盖症状 |
|---|---|
| hardfault | 跑飞/总线错误/栈溢出/未定义指令/NOCP/LOCKUP（按 CFSR 分支） |
| comm | I2C/SPI/UART 不通（配置层→时序层→数据流三层）+ 半双工方向切换 + I2C 总线被拉死 + SPI 读回全 FF/00 + UART 乱码 |
| dma | 丢数据/只收一次/错位/偶发损坏（含 Cache 一致性、DMAMUX） |
| can | CAN/CAN-FD 通信不通（物理层/位时序/过滤器/发送邮箱/bus-off） |
| rtos | 任务不跑/死锁/优先级反转/FromISR 大坑/时基没跑 |
| boot | 起不来/时钟卡死/向量表偏移/复位源判定/SWD 连不上 |
| pwr | 睡死叫不醒/唤醒后时钟回落/进不了低功耗/调试器影响/唤醒后 IO 误动作/电流降不下来 |
| usb | 识别不到/枚举失败/描述符/设备管理器感叹号/CDC 驱动/传输丢字节 |
| flash | 写不进/擦除失败/写完读旧值/busy 轮询/中断里擦除卡死/选项字节读保护 |
| rtc | 走时不准/掉电重置/备份域丢配置/LSE 未起振/唤醒定时器/读数跳变 |
| display | 全黑白屏/花屏/刷新撕裂/复位脉宽/触摸坐标偏移 |

## 覆盖边界（终态）

**十一棵决策树、74 个节点**：hardfault / comm / dma / can / rtos / boot / pwr / usb / flash / rtc / display。

**覆盖范围**：程序崩溃与总线错误、串口/SPI/I2C/CAN 链路、DMA、RTOS 调度、上电与启动、低功耗、USB、片上 Flash、RTC、LCD 显示——每条决策路径都"先采集证据再判断"。

**不覆盖（明确非目标）**：
- 寄存器事实查询（复位值/位定义）→ `embedded-register-lookup`
- 寄存器写入代码核验 → `embedded-register-verify`
- 配置语义的坑（上拉/采样时间/CPOL 等，未踩到故障时）→ `embedded-peripheral-pitfalls`
- 时序/波特率的数值计算 → `embedded-timing-calc`
- 电机控制行为故障（过流/抖动/磁编码器校准）→ 电机控制领域
- 纯 RTL 功能实现/代码生成、协议报文解析实现 → 非排障知识，不在此库
- 芯片选型、板级原理图与 PCB 设计 → 非排障知识，不在此库

未知的故障现象不编造决策路径；检索不到时明说并给出最接近节点。

## 根因调查纪律（v1.1.0 起，调用决策树之前先走）

用户报了 bug / 测试失败 / 行为异常时，先按 [四阶段根因调查纪律](references/root-cause-discipline.md) 走：**未完成根因调查不许提修复方案**。四阶段 = 根因调查（产出事实清单，不含推测）→ 模式分析（2–3 个排序假设）→ 假设验证（一次只改一个变量）→ 修复实现（先写失败用例）。连续 3 次修复失败 → 停下质疑架构，不做第 4 次硬改。各项决策树是阶段 1 的取证工具，不替代流程。

## 总原则（回答时必须遵守）

1. 先问配置再谈玄学：大多数"诡异问题"是时钟没开/引脚没配/优先级冲突。
2. 每一步要有可观测证据：回读寄存器、示波器、逻辑分析仪。
3. 一次只改一个变量。
4. 区分"配置错"（查本库）与"行为错"（外部器件/电机域另查）。
5. **A12 只给证据、不越权下最终结论**：决策树节点与脚本输出只提供排查动作、观测位置与预期读数；最终根因结论必须由实测证据链闭环后确认，未验证的节点只能标为「假设」并附下一步验证动作。

详细路径见 `references/trees.md`（由 assets/trees.json 自动生成，与检索数据同源）。

## 结构化节点（v1.6.0 起）

`dma`、`hardfault`、`comm`、`rtos`、`boot` 五棵树共 32 个节点已从「自然语言建议」升级为可执行流程（其余树尚未全部结构化，不要当成 74 个节点都已完成）：

```json
{
  "evidence": [{"step": 1, "artifact": "DMA_SxCR", "expect": "...", "how": "读寄存器"}],
  "decision": {"if": "CIRC=0 且未重启", "then": "判定为模式问题", "else": "转 DMA-CONFLICT"},
  "tool": {"skill": "embedded-code-reviewer", "command": "reviewer.py --dir . --dma", "when": "有源码时"}
}
```

- `search` 文本输出按「取证步骤 → 判定 → 工具 → 对策」展开；`--format json` 带 `evidence/decision/tool/confidence`。
- 没结构化的节点照旧走 `action`，不会因为升级丢内容。
- 自检会检查结构化节点的字段完整性；字段缺了 `demo` 直接失败。

## 报告导出回读与风险标签（A1 / A15）

- **风险标签（A15）**：检索与输出决策树路径为 `Read-Only / Headless`；带 `--json-out`/`--md-out` 导出排障报告时为 `Local-File-Write`。
- **A1 写后回读步骤**：导出 `--json-out`/`--md-out` 后独立重读文件，核对导出的节点路径与条目数和终端输出一致（防长路径被截断或写盘失败静默丢尾部），再发给现场执行取证。
## Gotchas（踩坑实录）

> 以下条目均来自本技能真实测试断言与既有规则行为，非推测；复现依据见对应测试文件。

- **失效**：把检索不到（`E_NOT_FOUND`）或树外现象硬套进最近的一棵树上，编出不存在的节点路径  
  **绕法**：本技能只给库内 11 棵树 74 个节点的真实路径；查不到就明说未命中并转通用取证动作（`test_search_no_hit_is_explicit` 锁定）。
- **失效**：跳过节点里的 evidence 取证动作直接按「高频根因排序」换件或改代码  
  **绕法**：高频排序只是经验先验不是本机根因概率；必须先做节点给的回读/测量动作，满足 decision 条件后再下判断。

## 能力边界

- **明确不做**：不提供库外树路径或编造不存在的节点，不替代真机在线测量与示波器/逻辑分析仪取证；不直接修改固件或执行烧录操作。
- **已知限制**：覆盖范围限于内置 11 棵树 74 个节点，未收录的新芯片/新外设故障现象只能给通用取证建议；高频根因排序是经验先验而非本机故障概率，须按节点 evidence 动作实测确认。
- **证据强度**：树规模、检索未命中与路径存在性经本地测试验证 [实测]；各节点根因排序为经验整理 [自述]，未经第三方审核，不宣称已审核。

## 版本记录

> **版本号按发布批次编号**（2026-12-09 归一）。一个待发布批次 = 一个版本号，档次取批次内最高语义级别：
> MAJOR 能力边界变化 / MINOR 新增可独立使用入口 / PATCH 修 bug 与文案 / 纯内部重构不升版。
> 此前按每次改动机械递增（1.5.0→1.7.0），未上传的编号已重排；旧号只作历史索引，见下方「原编号」。

| 版本 | 日期 | 档次 | 本批次摘要 |
|---|---|---|---|
| 未发版（源码增补） | 2026-12-28 | 总原则新增 A12「工具/决策树只给证据、观测位置与验证动作，最终根因结论须实测证据链闭环后确认」；版本号未动 |
| 1.4.5 | 2026-12-22 | 补 allowed-tools 声明；根因纪律「加诊断日志」一条加脱敏警告（不记录密钥/令牌/个人信息/用户输入原文/完整配置，只记最小定位字段） |
| 1.4.4 | 2026-12-22 | 同步共享证据模块 etk_evidence：仅有未决 unknown 时结论改为 undetermined、退出码 3（不再当通过） |
| 1.4.2 | 2026-12-09 | PATCH | **跨平台基线校正，无功能变化**：原 1.1.0 低于线上已发版本（SkillHub 1.4.1 / ClawHub 1.4.0），平台拒收倒退版本，故上调至 1.4.2；未改任何功能 |
| 1.1.0 | 2026-12-02 ~ 12-09 | MINOR | comm 树 4→7、pwr 树 4→6，节点 69→74；dma/hardfault/comm/rtos/boot 共 32 个节点补 `evidence`/`decision`/`tool` 结构化字段；新增 `references/root-cause-discipline.md` 四阶段根因调查纪律（硬门槛：未完成根因调查不许提修复）。树与节点总数仍为 11 棵 / 74 节点 |
| 1.0.0 | 2026-11-13 | — | 首发基线（线上实际：SkillHub 1.4.1 / ClawHub 1.4.0） |

### 1.1.0 明细（原编号 1.5.0–1.7.0 已作废，按时间倒序）

| 原编号 | 日期 | 变更 |
|---|---|---|
| 1.7.0 | 2026-12-09 | 对标阿里云官方「系统化调试」+ superpowers systematic-debugging，新增 `references/root-cause-discipline.md` 四阶段根因调查纪律（硬门槛：未完成根因调查不许提修复；五种根因追踪法；3 次失败质疑架构）；不改 11 棵树 74 节点，只加入口流程 |
| 1.6.2 | 2026-12-03 | 将已有 boot 树 5 个节点（clock-stuck、vtor、reset-source、boot-pins、swd-locked）补上 evidence/decision/tool；不新增树或节点，仍为 11 棵 / 74 节点。 |
| 1.6.1 | 2026-12-03 | 将已有 rtos 树 5 个节点（task-not-run、deadlock、prio-invert、nvic-map、tick-dead）补上 evidence/decision/tool；不新增树或节点。 |
| 1.6.0 | 2026-12-02 | dma/hardfault/comm 三棵共 22 个节点结构化：新增 `evidence`（取证步骤）、`decision`（if/then/else）与 `tool`（该调哪个技能/命令）；`search`/`show` 文本与 JSON 均输出结构化字段；自检增加字段完整性检查。节点数与检索关键词未变 |
| 1.5.0 | 2026-12-02 | comm 树 4→7（I2C 总线被拉死与 9 脉冲解救、SPI 读回全 FF/00、UART 乱码的时钟源与电平判据）、pwr 树 4→6（Standby 唤醒等同复位、低功耗电流降不下来），节点 69→74；修一处缺前缀的失效跳转；补 README 与上架平台字段 |
