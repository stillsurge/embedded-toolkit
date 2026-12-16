---
name: "embedded-code-reviewer"
description: "一段嵌入式C/C++代码喂进来，30秒揪出会让板子死机的雷：ISR里调延时函数、共享变量缺volatile、数组越界、除零、memcpy超限等27条规则，逐条附MISRA C:2012/C++:2008映射与修复建议，一键生成中文HTML审查报告，支持CI门禁。另有项目级检查：`--nvic` 看优先级分组/FreeRTOS 约束/未实现 handler，`--dma` 看流通道冲突/数据宽度/循环回调/Cache，以及可复现的 NDTR/ERR/MUX/REQ（无映射表时 MUX 不猜请求号）；可输出统一证据报告与 SARIF。只问某条规则怎么改时直接给改法与判据；要审整个工程时逐文件过，按必改/待确认/可忽略三档给结论。不用于：硬件原理图/PCB 审查（用 hw-pcb-review）、交付前逐项清单核对（用 hw-review-checklist）、电机症状定位（用 embedded-foc-diagnose）、寄存器位名与地址事实（用 embedded-register-verify）。；ISR 里调 HAL_Delay、共享变量缺 volatile、数组越界等静态审查。"
license: "MIT"
compatibility: "Python 3.10+，仅标准库，离线运行；不联网、不执行用户代码。"
metadata:
  author: "fangcun"
  version: "1.2.0"
  display_name: "嵌入式代码审查"
  display_name_en: "Embedded C/C++ Code Reviewer"
  examples_zh:
  - "帮我审一下这个中断服务函数"
  - "这段代码能过 MISRA 吗"
  - "固件偶尔跑飞，先审一遍代码"
---
# 嵌入式代码审查

给嵌入式 C 代码做"体检"：不用编译、不用装工具链，喂一段代码进来，按高危/中危/低危分级输出问题清单，每条带位置、原因、修复建议和 MISRA C:2012 规则编号引用。

## 什么场景该用它

- **中断里埋雷**：ISR 里调 `HAL_Delay`/`printf`/`vTaskDelay`，现场就是随机死机、-hardfault，编译器一个警告都不给——规则 1/7/16/22 专抓这类
- **抢不出来的玄学 bug**：中断和主循环共享的变量忘加 `volatile`，开优化后主循环永远读不到新值——规则 2 覆盖 =/++/--/复合赋值全部写法
- **过 MISRA/功能安全审查**：每条问题附 MISRA C:2012 编号引用（经 IAR C-STAT/Klocwork/Parasoft 多源核实，无杜撰编号）
- **接手陌生工程**：`--dir` 批量扫描整个目录，HTML 报告一图看懂哪里最烂

## 30 秒看效果

喂入一段真实风格的定时器中断代码：

```c
volatile uint32_t g_adc_raw;
uint8_t g_frame_ready;
void TIM1_IRQHandler(void) {
    HAL_Delay(5);                       // ← 想等 ADC 稳定
    g_adc_raw = ADC1->DR;
    g_frame_ready++;                    // ← 主循环会读它
    uint8_t buf[4];
    buf[5] = 1;                         // ← 手滑
    int total = g_adc_raw * 4096;
    switch (g_frame_ready) { case 1: break; }
    vTaskDelay(10);
}
```

审查输出（**评分 66/100**，4 高危 2 低危）：

| 规则 | 级别 | 位置 | 问题 | MISRA |
|------|------|------|------|-------|
| R2 | 🔴 高危 | L2 | 中断共享变量 `g_frame_ready` 未加 volatile（`g_adc_raw` 已有则豁免） | — |
| R1 | 🔴 高危 | L4 | ISR 中使用阻塞函数 HAL_Delay——中断里卡 5ms，全系统中断延迟被拖死 | — |
| R3 | 🔴 高危 | L8 | 数组 `buf` 索引 5 越界（声明大小 4），踩坏栈上相邻内存 | R18.1, R1.3 |
| R16 | 🔴 高危 | L11 | ISR 中调用 FreeRTOS 阻塞 API vTaskDelay（应改用 FromISR 变体） | — |
| R12 | 🟢 低危 | L9 | 变量 total 定义后未使用 | — |
| R15 | 🟢 低危 | L10 | switch 缺少 default 分支 | R16.4 |

## 快速上手

**Agent 调用**（本 skill 场景）：提供 `file_path`（文件）、`dir`（目录递归）或 `code`（粘贴代码）任一，可选 `rules: all/high/medium/low`。

**命令行**：

```bash
python reviewer.py main.c                    # 单文件全规则
python reviewer.py main.cpp                  # C++ 文件（轻量支持，含裸 new 检测）
python reviewer.py main.c high               # 只看高危
python reviewer.py --dir ./src               # 整个目录（.c/.h/.cpp/.hpp 全识别）
python reviewer.py --dir ./src all --html report.html   # 目录 + HTML 报告
```

exit code：0=无问题、1=发现问题、2=用法/内部错误（CI 集成友好）。

## 项目级检查（NVIC / DMA）

逐文件规则看不出的问题，用项目级检查补：

```bash
python reviewer.py --dir ./Core --nvic --freertos      # 中断优先级表 + FreeRTOS 约束
python reviewer.py --dir ./Core --dma --chip STM32F407 # DMA 流/通道冲突、宽度、循环回调、Cache
python reviewer.py --dir ./Core --nvic --dma --report-json report.json --sarif report.sarif
```

| 规则 | 级别 | 判据 |
|---|---|---|
| NVIC-GRP-001 | 高 | 同一工程多处设置不同优先级分组 |
| NVIC-RTOS-001 | 高/低 | SysTick/PendSV/SVC 优先级高于 `configLIBRARY_MAX_SYSCALL_INTERRUPT_PRIORITY`；若工程启动调度器且赋值在应用层，降「低」（FreeRTOS 端口会覆盖） |
| NVIC-RTOS-002 | 高 | 调用 `...FromISR` 的中断优先级过高；支持 HAL 回调 `->Instance` 映射与 CMSIS-RTOS2 `osMessageQueuePut` 等 ISR-safe API |
| NVIC-HANDLER-001 | 低 | 扫描范围内未找到 handler 实现（可能在库/未扫描目录；支持 `#ifdef/#else` 分支多个 handler 名、宏别名双向识别） |
| NVIC-PRIO-001 | 提示 | 多个中断使用相同抢占/子优先级（按组一条，列出全部中断） |
| DMA-CONFLICT-001 | 高 | 同一控制器同一流/通道被多个 handle 占用 |
| DMA-ALIGN-001 | 高 | PSIZE/MSIZE 与外设寄存器宽度不一致 |
| DMA-CIRC-001 | 低 | 循环模式但扫描范围内未见 `*CpltCallback`；轮询读取可忽略，中断驱动需双缓冲 |
| DMA-CACHE-001 | 中 | 启用 D-Cache 但未见 DMA 缓冲的 Cache 维护（标「需实测」） |

> 给不出 `file:line` 的项不报；宏/条件编译无法确定时置信度降为「推断」；未收录芯片不猜 DMA 映射。

CI 门禁（只拦新增，基线吸收已知）：

```bash
# 1) 首次：把现有问题收进基线
python scripts/ci_scan.py --dir ./Core --baseline ci-baseline.json --update-baseline
# 2) CI：只拦新增的 medium 及以上；退出码 0=通过 1=有新增 2=用法错误
python scripts/ci_scan.py --dir ./Core --baseline ci-baseline.json
# 行号经常变动的工程可按「规则+文件」匹配；也可只拦 high
python scripts/ci_scan.py --dir ./Core --baseline ci-baseline.json --match file --fail-on high
# 默认只看 NVIC-*/DMA-* 项目级；要把逐文件通用规则也纳入，显式加 --all-rules
python scripts/ci_scan.py --dir ./Core --baseline ci-baseline.json --all-rules
# 基线 root 与工程名不一致时，严格模式直接报错
python scripts/ci_scan.py --dir ./Core --baseline ci-baseline.json --strict-root
```

可直接复制的 CI 模板（不自动接入你的仓库）：`templates/github-actions.yml`、`templates/gitlab-ci.yml`；基线管理说明见 `templates/README.md`。

真实工程验证（2026-12-02）：STM32G4 MCSDK 工程 `Src` 17 个文件，0 条高/中危；4 个 handler 通过 `#define TIMx_UP_M1_IRQHandler TIM1_UP_TIM16_IRQHandler` 这类宏别名实现，已识别，不再误报为「未实现」。

真实工程验证（2026-12-03）：H7/H5 与开源工程暴露并修掉 4 个解析缺陷——① handle 声明与 `.Instance` 相距 >3000 字符时漏识别（CubeMX 常见），改为搜索声明后全文；② CMSIS 头里的 `SCB_InvalidateDCache` 函数定义被误当作工程已做维护（导致 Cache 规则永不触发），DMAMUX/错误回调检测也受 HAL 头污染，统一排除 `Drivers/CMSIS/HAL/Middlewares`；③ H5 链表 DMA（`HAL_DMAEx_List_*`）请求写在 `NodeConfig.Init.Request`，不再误报 handle 缺 Request；④ `DMA_MEMORY_TO_MEMORY` 不需要外设请求位，不再误报。样本：ST 官方 H743 `DMA_FIFOMode`（有 `SCB_InvalidateDCache`，真阴性）、VNA（F7，D-Cache+DMA，无维护，报 `requires_test`）、本机 H7 RS485 与 H5 `DMA_LinkedList`/`ADC_MultiChannelSingleConversion`（0 误报）。


## 按问题翻哪一份

27 条规则在下面速查表里；想深究某一条、或觉得「它报错了」，去分册：

| 你在做什么 | 读哪 | 那份给什么 |
|---|---|---|
| 先看这工具能查什么 | 下面「检测规则速查」 | 27 条一句话判据 + 级别 |
| 报告说我有问题，我认为是误报 | [误报边界](references/false-positive-guide.md) 第二节 | 逐条列「会误报的形态 / 必须改的形态 / 已内建豁免的形态」 |
| 想知道某条规则到底怎么判 | [误报边界](references/false-positive-guide.md) 第三节 | 五条最易争议规则的详解与判断标准 |
| 想合规/过审 | [MISRA 映射](references/misra-mapping.md) | 每条规则对应的 MISRA C:2012 条款 |
| 同一份代码 GCC 过了 Keil AC6/IAR 炸了 | [编译器差异](references/编译器差异坑清单.md) | 17 条三家编译器差异：结构体对齐/char 符号性/位域布局/严格别名/空循环被删/浮点 printf，每条给踩坑现象与规避写法 |
| 要接 CI 门禁 | 下面「快速上手」+ `high` 档 | 只报高危，误报率最低 |

## 审查结论怎么给（证据矩阵）

审查最容易出的问题不是漏报，是**报了但用户不认**——三条里两条是误报，之后真问题也没人看。
所以每条结论都要能对上证据：

| 你要下的结论 | 必须有 | 不算 |
|---|---|---|
| 「这段代码安全」 | `all` 档跑完零 issue + 人工核对过 ISR 调用链（工具只看直接调用） | 只跑 `high` 档没报就说安全 |
| 「这个高危必须改」 | 报告里的行号 + 具体越界/溢出原因 | 只给规则名「违反了 R3」 |
| 「这是误报」 | 在分册第二节的豁免表里找到对应形态 | 「我觉得没问题」 |
| 「改完干净了」 | 改前改后各跑一次，issue 数只减不增 | 只看最后一次输出 |
| 「可以接 CI」 | `high` 档在历史代码上跑过，确认误报可接受 | 拿 `all` 档误报一堆就上流水线 |

**一条铁律**：报告没给行号和原因的问题，不要转给用户——那是把噪声当交付。

## 检测规则速查（27 条）

| # | 级别 | 规则 | 一句话 |
|---|------|------|--------|
| 1 | 🔴 | ISR阻塞调用 | ISR 里调 HAL_Delay/printf/malloc/free |
| 2 | 🔴 | 共享变量缺 volatile | 中断↔主循环共享变量，覆盖全部写法，含数组元素 |
| 3 | 🔴 | 数组越界 | 变量索引无边界检查、循环 `i<=N` off-by-one（识别循环头豁免） |
| 4 | 🔴 | 硬编码寄存器值 | 裸数字直写寄存器（#define 封装豁免） |
| 16 | 🔴 | FreeRTOS API in ISR | 调任务级 API（FromISR 变体不报） |
| 19 | 🔴 | 寄存器指针解引用 | `*(volatile uint32_t*)0x40000000` |
| 22 | 🔴/🟢 | RT-Thread API in ISR | 挂起类/内存类/对象创建类 high；timeout=0 试探型 low；release/send 合法不报 |
| 5 | 🟡 | 临界区未配对 | __disable_irq 后未开中断 |
| 6 | 🟡 | 整数溢出 | 乘法无范围检查（含 return 表达式） |
| 7 | 🟡 | ISR 中浮点运算 | 惰性压栈开销 |
| 8 | 🟡 | malloc 未判空 | 动态分配后不检查 NULL |
| 10 | 🟡 | 浮点 == 比较 | 应改范围判断 |
| 11 | 🟡 | sprintf 溢出风险 | 应改 snprintf |
| 17 | 🟡 | 大局部数组 | 局部数组累计 ≥512B 耗任务栈 |
| 18 | 🟡 | 递归函数 | 无 MMU 的 MCU 上栈溢出风险 |
| 20 | 🟡 | 裸 int 位域 | 符号性实现定义（C99 6.7.2.5） |
| 21 | 🟡 | 宏副作用 | `#define NEXT(n) ((n)++)` 类陷阱宏（豁免口径经语料校准） |
| 23 | 🟡 | C++ 裸 new | 非放置形态 `new`（禁异常环境致命），仅扫 .cpp/.hpp |
| 9 | 🟢 | 硬编码延时 | 主流程延时（ISR 内由 R1 覆盖） |
| 12 | 🟢 | 未使用变量/函数 | 定义后未引用 |
| 13 | 🟢 | 魔术数字 | 裸数字（下标/实参豁免） |
| 14 | 🟢 | 函数缺注释 | 非 static 函数（CubeMX 生成函数豁免） |
| 15 | 🟢 | switch 缺 default | — |
| 24 | 🟢 | 十六进制字面量缺 u/U 后缀 | ≥`0x80000000` 且参与运算（MISRA C:2012 R7.2 轻量口径） |
| 25 | 🔴 | 除数为零 | 除法/取模除数为常量 0（C11 6.5.5 未定义，Cortex-M 上 UsageFault/HardFault） |
| 26 | 🔴 | memcpy 长度超限 | memcpy/memset 等长度实参超过目标数组大小（sizeof(更大数组) 同抓） |
| 27 | 🟡 | 数组形参 sizeof | 形参数组被调整为指针，sizeof 得到 4/8（C99 6.7.5.3） |

完整 MISRA 映射表与编号核实说明见 `references/misra-mapping.md`；历史版本明细见 `references/CHANGELOG.md`。

## 输出

JSON：`summary{high,medium,low,total}` + `issues[]{rule_id,severity,line,title,description,suggestion,misra,misra_refs}` + 评分（100 分起，高危-8/中危-4/低危-1）。`--dir` 模式额外含 `top5_files` 与每文件明细；`--html` 时 JSON 中 `html_report` 字段指向生成的报告文件；`--report-json` 写统一证据报告（`etk-report/1.0`，含置信度与未验证项），`--sarif` 写 SARIF 2.1.0。

## 可靠性与已知边界

- **误报控制经真实语料校准**：2-IMU + 9-other 全量池 170,991 个手写嵌入式文件、seed 20260914 抽样 400 实测，0 扫描错误，各规则命中分布与验收线比对通过；历史误报治理明细（ISR 判定根除、HAL 驼峰回调、递归 97%→0 等）见 references/CHANGELOG.md 变更记录
- **120 项测试断言**（tests/test_reviewer.py）全部通过，含每条规则正反例与 MISRA 映射断言
- 已知残留（有意取舍，非缺陷）：规则 3 全小写枚举常量下标仍报；规则 21 不扫 #define 续行、CMSIS 无前缀寄存器宏残留个位数命中；规则 20 按缩量口径 stdint 位域不报
- 不替代编译器警告与专业静态分析工具（PC-lint/Coverity）；MISRA 映射供合规参考，正式合规请用正式工具复核

## 版本记录

> **版本号按发布批次编号**（2026-12-09 归一）。一个待发布批次 = 一个版本号，档次取批次内最高语义级别：
> MAJOR 能力边界变化 / MINOR 新增可独立使用入口 / PATCH 修 bug 与文案 / 纯内部重构不升版。
> 此前按每次改动机械递增（patch 到 10、minor 到 11），未上传的编号已重排；旧号只作历史索引，见下方「原编号」。

| 版本 | 日期 | 档次 | 本批次摘要 |
|---|---|---|---|
| 1.2.0 | 2026-12-02 ~ 12-09 | MINOR | 项目级检查 `--nvic`/`--dma`（9 条规则）、CI 扫描器 `scripts/ci_scan.py` 与两套 CI 模板、两册参考（误报指南 / 编译器差异坑清单）、SARIF 与 `--strict-root`、HAL 回调与 CMSIS-RTOS2 覆盖；明细 12 条见下 |
| 1.1.0 | 2026-11-13 | — | 平台已发布基线（SkillHub / ClawHub 均 live） |

### 1.2.0 明细（原编号 1.2.0–1.3.10 已作废，按时间倒序）

| 原编号 | 日期 | 变更 |
|---|---|---|
| 1.3.10 | 2026-12-09 | 路由描述加固：与 `register-lookup` / `register-verify` 的边界重写，公平复测 8/11。**此前只升版本未留记录，本次补齐** |
| 1.3.9 | 2026-12-03 | `NVIC-RTOS-002` 覆盖 HAL 回调（`->Instance == USARTx/TIMx`）与 CMSIS-RTOS2 `osMessageQueuePut`/`osSemaphoreRelease` 等 ISR-safe API；`Middlewares/Third_Party`、`Middlewares/ST` 与已知组件仍排除，`Middlewares/MyLib` 自定义代码改为扫描；`ci_scan` 新增 `--strict-root`。新增 6 项回归 |
| 1.3.8 | 2026-12-03 | `scripts/ci_scan.py` 加固：内部错误退出码统一 2、显式基线不存在报 2、基线 `match` 不一致报 2、`scope`/`root` 不一致提示；GitHub Actions 模板补 `security-events: write`。新增 2 项回归 |
| 1.3.7 | 2026-12-03 | 新增可复制 CI 模板 `templates/github-actions.yml` / `templates/gitlab-ci.yml` 与基线说明 `templates/README.md`，按标准流程交付但不自动接入真实仓库；新增 2 项模板回归 |
| 1.3.6 | 2026-12-03 | `scripts/ci_scan.py` 默认范围收敛为 `NVIC-*`/`DMA-*` 项目级问题，逐文件通用规则需 `--all-rules`；修掉真实 H7 `Core/Src` 把 18 条通用规则误收进 NVIC/DMA 基线的问题。真实工程默认 0 条项目级问题、直接通过；新增 1 项范围回归 |
| 1.3.5 | 2026-12-03 | 新增 `scripts/ci_scan.py`：把 `--nvic/--dma` 接进 CI，按基线只拦新增问题，支持 `--update-baseline`、`--match file`（忽略行号漂移）、`--fail-on high`、`--sarif`；新增 3 项回归。真实 H7 RS485 `Core/Src` 18 条基线复跑通过 |
| 1.3.4 | 2026-12-03 | `--nvic` 补 CMSIS 两参数 `NVIC_SetPriority(IRQn, prio)` 解析（nRF/裸机常用，此前完全不计入优先级，RTOS-001/002 会漏判）；新增回归。136 个真实 FreeRTOS 工程复扫仍 0 high/medium；未找到 RTOS-002 真实正例 |
| 1.3.3 | 2026-12-03 | 真实 NVIC 样本修复（136 个 FreeRTOS 工程）：识别 `#ifdef/#else` 分支里同函数多 handler 名（ST USB `OTG_FS/HS_IRQHandler`，消除误报）；宏别名双向识别（`UART0_IRQHandler`→`UARTE0_UART0_IRQHandler`）；解析 `5U/0U` 整数后缀；调度器启动前的 SysTick/PendSV 赋值降「低」（FreeRTOS 端口会覆盖）；`NVIC-PRIO-001` 按优先级组合并，159 条噪声降到 39 条。真实 136 工程 high/medium = 0 |
| 1.3.2 | 2026-12-03 | 真实 H7/H5 DMA 样本修复：handle 声明到 `.Instance` 不再限 3000 字符；cache 维护/DMAMUX/错误回调检测只看工程自有代码，排除 CMSIS/HAL 头（此前 `SCB_InvalidateDCache` 定义让 `DMA-CACHE-001` 永不触发、HAL 的 DMAMUX 宏让 F7 误报）；识别 H5 链表 DMA 的 `NodeConfig.Init.Request`；`DMA_MEMORY_TO_MEMORY` 不报缺外设请求。真实样本：ST H743 `DMA_FIFOMode` 真阴性、VNA 报 `requires_test`、本机 H7 RS485 与 H5 两个官方例程 0 误报 |
| 1.3.1 | 2026-12-02 | 真实 DMA 样本修正：`DMA-CIRC-001` 从「中」降「低」（ADC/DAC 轮询是正常用法），回调识别放宽到任意 `*CpltCallback`/`*HalfCpltCallback`（`HAL_ADC_ConvCpltCallback` 不再误报）；`NVIC-HANDLER-001` 降「低」并支持 `#define` 宏别名 handler。真实 7 个工程：DMA 冲突/宽度 0 误报，循环回调 3 条降为 low |
| 1.3.0 | 2026-12-02 | 新增项目级检查 `--nvic` / `--dma`（9 条规则）；新增 `--report-json` 统一证据报告与 `--sarif`；规则集与逐文件检测逻辑未改 |
| 1.2.0 | 2026-12-02 | 新增两册参考：`false-positive-guide`（27 条规则逐条的误报形态、必须改的形态与已内建豁免机制）与 `编译器差异坑清单`（17 条：结构体对齐 / char 符号性 / 位域布局 / 严格别名 / 空循环被优化删除 / 浮点 printf）；SKILL 加「按问题翻哪一份」路由与审查结论证据矩阵；补齐上架平台字段与 README 五要素。规则集与检测逻辑未改 |
