---
name: "motor-pid-tuner"
description: "专注 FOC 电流环/速度环/位置环 PI 参数整定与调参诊断：震荡、超调、稳态误差怎么破；含三环计算、Z-N法、阶跃仿真、真机 CSV 实测分析（--mode analyze-live，四态判据、采样率不足 UNVERIFIED）、稳定性裕度、带宽建议、参数反算。只要一组参数时直接算完并给判据；要整套调参时四段走完并给阶跃验证方法。不用于：代码生成与定点化（用 motor-codegen-suite）、参数辨识与温度补偿（用 motor-identification）、观测器/弱磁/保护/抗饱和（用 motor-advanced-control）、症状排障（用 embedded-foc-diagnose）、器件选型（用 motor-powerstage-design）。越界模式已迁出，调用会明确转介。"
license: "MIT"
compatibility: "Python 3.10+，仅标准库，离线运行；不联网、不执行用户代码。"
metadata:
  author: "fangcun"
  version: "2.0.2"
  display_name: "电机 PI 参数整定"
  display_name_en: "Motor PI/PID Tuner"
  examples_zh:
  - "这个电机电流环 PI 该给多少"
  - "速度环一加速就震荡"
  - "阶跃响应超调 30%，怎么调"
---
# 电机PID调参器 2.0.0

> **更新 v1.3.0**：`--mode analyze-live` 真机阶跃响应 CSV 分析——纯标准库解析，算超调/上升时间/稳态误差并给四态判据（PASS/FAIL/UNVERIFIED/NA），采样率不足一律 UNVERIFIED。数据格式与判据口径见 [分册 D](references/live-step-capture.md)。只读 CSV，不接串口、不烧录。

> **更新**：新增「30 秒上手」——从核心模式到三环一键计算的实测命令路径（内置参数库已迁至 motor-identification），新用户不用再啃模式表。

> **更新**：`report_gen.py --format html` 落地——单文件 HTML 调参报告（内嵌 SVG 阶跃响应仿真曲线、三环参数卡、保护阈值表、校验结果分色），可直接分享/存档。

> **更新**：异常兜底消息全中文化并附自助排查提示（`python main.py <模式名> --help`）；frontmatter 补 version 字段对齐三包口径。
>
> **更新**：修复 validate 模式参数不全时的误导性警告，补充位置环数字域 Kd 说明。

## 什么场景该用它

- **拿到电机参数不知道 PID 怎么起**：给 Rs/Ls/J/Kt，按期望带宽直接算出三环 PI/PID（连续域+数字域+Q 格式），不用翻公式
- **调参时震荡/超调/稳态误差**：描述现象，给出诊断与对策（Kp/Ki 朝哪调、要不要加 anti-windup）
- **要出一份能发群里的调参报告**：`--format html` 一键生成可视化报告，参数+曲线+保护阈值+建议一页带走
- **量产前的防护与校验**：过流/过压/过温/堵转阈值、参数合理性 sanity check、温升灵敏度

基于电机物理参数和期望带宽，自动计算 FOC 三环（电流环/速度环/位置环）PI/PID 参数。**v2.0 能力边界**：`main.py` 只保留 12 个核心整定模式，外加独立报告生成器（report_gen.py）；代码生成、参数辨识与验证、高级策略（含保护/无感启动）已拆为三个独立技能，调用旧模式会返回 exit 3 + 明确转介。

> **调用方式**：`python main.py --mode <mode> [参数...]`，模式名为 `current`/`speed`/`position` 等（不是 `current_loop`）。报告生成用独立脚本 `python report_gen.py`。

## 30 秒上手

参数从哪来？内置 10 款电机参数库已迁至 `motor-identification`（`--mode preset`）——在本技能里跑 `--mode preset` 会返回 exit 3 转介。本技能从"给定参数 → 算三环"开始（以下命令均实测可跑）：

```bash
# 1) 取一颗具体电机的完整参数（自动推算 psi_f / J）— 走独立技能
python ../motor-identification/scripts/identify.py --mode preset --preset-name 2207-1500KV

# 2) 三环一把算：把上一步的参数喂进去（--bw 是电流环带宽，速度/位置环自动按 10:1:0.1 折算）
python main.py --mode all --rs 0.052 --ls 0.0000085 --j 0.001 --kt 0.0065 --psi-f 0.00061905 --pole-pairs 7 --bw 1000 --vbus 12 --imax 20
```

第 3 步输出：三环 Kp/Ki/Kd（连续域+数字域）、带宽比检查、Q 格式 C 宏、前馈系数。只需要电流环的话更简单：`python main.py --mode current --rs 0.052 --ls 0.0000085 --bw 1000`，三个参数就够。

## 工作流程（四段，按需读分册）

整体四段，每段的细节在分册里，主文档只留骨架和判据：

| 阶段 | 做什么 | 细节在哪 |
|---|---|---|
| ① 认需求 + 收参数 | 判断用户要算哪个环、要什么产物；按模式把参数收齐，每个参数说明从哪来 | [A 需求与参数](references/intake-guide.md) |
| ② 选模式并调用 | 核心 12 模式定位（三环计算 / Z-N / 诊断 / 仿真 / 真机实测 / 稳定性 / 带宽 / 反算），每种模式的完整参数清单；越界模式已拆到三个独立技能 | [B 模式速查](references/modes-reference.md) |
| ③ 解读结果 | 数字必须配判据：相位裕度、带宽比、饱和风险、离散化误差分别怎么看 | [C 结果解读](references/result-reading.md) |
| ④ 交付 | 给参数 + 给判据 + 给验证方法，三样齐才算交付 | [C 结果解读](references/result-reading.md) 末节 |

**不要跳步**：跳过 ① 直接算，等于用错的参数算对的公式；跳过 ③ 只给数字，用户拿去烧板子。

### 三条不能省的话

1. **每个 Kp/Ki 都要带单位与物理含义**（V/A、V·s/A 之类），只说数字用户无法核对。
2. **必须给饱和与限幅判断**：算出来的输出是否超出 `--imax` / `--vbus` 允许范围，超了要明说会削顶。
3. **必须给验证方法**：算出参数后怎么用阶跃响应验证（`--mode simulate`），不给验证等于没交付。

## 输出格式示例

```
📊 电流环PI参数计算结果
━━━━━━━━━━━━━━━━━━━━━
电机参数：
  Rs = 0.5 Ω
  Ls = 2.0 mH
  期望带宽 = 1000 Hz (ωc = 6283 rad/s)

PI参数（连续域）：
  Kp = Ls × ωc = 2e-3 × 6283 = 12.57 V/A
  Ki = Rs × ωc = 0.5 × 6283 = 3141.6 V/(A·s)

PI参数（数字域，Ts=50μs）：
  Kp = 12.57
  Ki = 3141.6 × 50e-6 = 0.157

带宽检查：✓ 电流环带宽合理
调参建议：从Kp=8.8（70%）开始，观察电流阶跃响应
```

## 版本记录

| 版本 | 日期 | 变更 |
|---|---|---|
| 2.0.2 | 2026-12-09 | 修 speed 模式 `tau_mech=J/Kt`（量纲 A·s² 不是秒）→ 改为 `J/B` 或 `Rs·J/Kt²`，两者都没有时如实给 null；stability 增报 1.5Ts 总延迟相位裕度（此前只计 0.5Ts，偏乐观）；simulate 增 `--delay-samples` 被控对象延迟（默认 0 保持原行为）；28 项测试 |
| 2.0.1 | 2026-12-09 | 顶层声明一致性收口：description_en 去掉"30 modes + 代码生成/辨识/保护"的过时自称，30 秒上手不再教已迁出的 `--mode preset`，正文与版本记录的"11 核心"订正为 12 |
| 2.0.0 | 2026-12-09 | 能力边界收敛：19 个越界模式拆到 motor-codegen-suite / motor-identification / motor-advanced-control 三个独立技能；本技能保留 12 个核心整定模式，越界调用返回 exit 3 + 明确转介；22 项测试（含 6 组边界路由参数化测试），变异测试关掉路由被 6 项抓到并 md5 还原 |
| 1.3.0 | 2026-12-08 | 对标阿里云同名技能，补真机实测入口：`--mode analyze-live` 纯标准库 CSV 分析 + 四态判据 + fail-closed 采样率检查；新增分册 D（采集约定/指标口径/四态/闭环）；15 项回归通过，3 组变异测试（门槛放松/上升沿反转/fail-closed 关闭）全部被抓并 md5 还原 |
| 1.2.0 | 2026-12-02 | 拆册：SKILL.md 17.9KB → 5.7KB 入口，知识进 A 需求与参数 / B 30 种模式速查 / C 结果解读，主文档只留四段流程骨架与三条不能省的话；30 种模式经脚本核对无缺失；补 README 边界说明与上架平台字段 |
