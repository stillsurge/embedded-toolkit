# 更新记录

> 本文件在 zip 根（打包器要求），SKILL.md 只保留当前能力速查。

## 1.0.4 · 2026-11-30 · 穷尽式审查：一次性修 9 处问题

不再挤牙膏——写穷尽探针（work/lab/scripts/probe_governance_exhaustive.py）
一次扫 12 个边界，确认 9 处问题，本版一次修完并全部转成回归断言。

**check_layers.py（6 处）**
- 空 layers 静默假绿（最危险）：配置无层规则时全绿但根本没检查。加 validate_config，
  配置不合法一律 rc=2 并逐条列错：空 layers / 无名层 / 重复层名 / 层无 prefix / allow 引用未定义层
- 非法 JSON 抛 traceback -> 友好报错 rc=2
- #elif 活分支被误判死代码：条件编译状态机重写为 (active, taken) 二元组，
  正确处理 #if/#elif/#else/#endif 与嵌套
- 块注释里的伪 include 误报：加 strip_comments 保留行数地剥离注释
- 基线键没归一化：violation_key 改用归一化 include，../app/x.h 与 app/x.h 视为同一条
- 删掉定义了却没实现的 --new-only 假参数（baseline 已覆盖其语义）

**gen_rules.py（1 处 + 1 处）**
- init 遇已存在的 master 直接 return 0，导致派生文件一个都不建。改为不覆盖 master 内容
  但继续 sync + 记 ledger
- 顺带：受控清单篡改防护在 1.0.3 已做，本版补了 init 路径的 ledger 一致性

测试 42 -> 55 项；穷尽探针复跑 12/12 OK。升版 1.0.4 重新打包。
## 1.0.3 · 2026-11-30 · 条件编译/相对路径误漏报 + adopt 纳管闭环

- **修 #if 0 死代码误报（误报）**：#if 0（含嵌套）里的 include 被当真实依赖，
  CI 为永不编译的注释代码卡住提交。加条件编译栈跟踪：只跳过 #if 0 分支，
  #if 1 / #else 按真假翻转，#ifdef 宏条件保守照常检查（宁可报错不漏报）
- **修相对路径 include 漏报**：driver/ringbuf.c 里的 ../hal/gpio.h 识别不了落到 unknown
  不报，真越层被放过。加 normalize_include 把相对路径归一化到项目根再判层
- **新增 adopt 子命令**：项目已有手写 CLAUDE.md 时，sync 拒绝覆盖是正确的保护，
  但用户永远无法把它纳入管控。adopt 显式认领（原件备份 .bak）并加受控标记
- **修受控文件可篡改脱离管控（漏洞）**：check 只看当前文件有无标记，标记被删就
  伪装成手写永久豁免。加 docs/.ai-rules-controlled.json 受控清单作为状态真相源，
  清单内目标无论标记在不在都必须等于派生结果
- 回归测试 28 -> 42 项，新增条件编译四场景、相对路径、adopt 备份/纳管/篡改检测
## 1.0.2 · 2026-11-30 · 修复三处检查器缺陷 + 存量基线

- **修 external_ok 吞内部层（严重，核心功能失效）**：样例配置的 external_ok 含 hal/driver，
  恰与项目层名重名。is_external 先查白名单导致指向 HAL/Driver 的 include 被当外部库跳过——
  实测 driver/ringbuf.c 包含 hal/gpio.h（反向越层）漏报 0 处。改为能判到内部层优先于白名单
- **修同层引用误报**：上述修复后暴露 driver/ringbuf.c include driver/ringbuf.h 被报越层
  （Driver -> Driver），因 allow 未列自身。allow_map 现在自动加入本层
- **新增存量基线**：文章新代码不再变乱、老代码分批整改的落地。baseline 子命令存当前越层，
  check --baseline 只报新增；匹配键忽略行号（行号漂移不误报）。基线清理完删掉即回全量
- 回归测试 23 -> 28 项，新增层名冲突 bug 与基线豁免/新增仍报两组断言
- 升版 1.0.2，重新打包 WorkBuddy 发布包

## 1.0.1 · 2026-11-30 · 修复 check/sync 逻辑死结 + WorkBuddy 打包合规

- **修复 gen_rules.py 的 check/sync 不一致**： 遇到非本工具生成的手写规则文件拒绝覆盖，
  但  仍报该文件漂移 -> CI 永远红、用户无法自救。现改为 check 同样放行手写文件
  （打印 skip 说明），漂移只对本工具生成且内容变化或缺失报错，两者行为对齐
- 回归测试 22 -> 23 项，新增手写文件不产生漂移断言锁死一致性
- 补齐 WorkBuddy 平台打包要件：根目录 CHANGELOG.md、README_安装说明.md、
  examples_zh/en 展示字段、消除 SKILL.md 裸文件名引用
## 1.0.0 · 2026-11-30 · 首版：把"多模型协作不写乱"的约束层工具化

来源：团队用不同 AI 模型写嵌入式代码导致项目越来越乱的系统性治理方法。
定位：补现有工具箱的空白——已有工具全在"事后查"（核验/排障/审查），
     本 skill 补"事前约束 + 提交门禁"这一层，与 reviewer/verify 互补不重叠。

- **gen_rules.py**：单源规则派生器。一份主规则 -> CLAUDE.md / AGENTS.md /
  copilot-instructions.md / .cursor/rules/*.mdc / .windsurfrules；`init` 建主规则、
  `sync` 派生、`check` 查漂移（CI 用，退出码 1）；硬纪律：非本工具生成的文件拒绝覆盖
- **check_layers.py**：分层依赖检查。扫 #include 按目录判层，报告越层依赖，
  支持 text/md/json 三种输出、外部库白名单、unknown 宽松/严格两档；退出码 0/1/2
- **templates/rules-master.md**：主规则模板，三类内容（硬性禁止/项目约定/环境信息），
  含"AI 不得改头文件接口"和"必跑工具链"纪律
- **templates/component-catalog.md**：可复用组件清单模板（防重复造轮子），
  每条写清头文件/接口/适用/不适用
- **templates/prompt-template.md**：团队统一提问模板，关键是贴头文件 + 运行上下文 + 风格范例
- **templates/header-contract.h**：头文件契约模板，注释写清阻塞性/线程安全/ISR 可否/满时返回
- **references/review-checklist.md**：人评审 AI 代码的七项检查表 + 提交纪律三条
- **tests/test_governance.py**：自检套件，覆盖两脚本的正例/反例/边界（含变异测试）
