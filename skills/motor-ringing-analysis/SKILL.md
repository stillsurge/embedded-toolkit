---
name: "motor-ringing-analysis"
description: "开关节点振铃量化与 RC 缓冲设计：80% 电压裕度判据（25V 管峰值 ≤20V）、寄生电感反推、RC snubber 阻值/容值/损耗、IDRIVE 与 EMI 实测档位参考。公式全部来自 TI SLPA010/SLVA714 原厂应用报告，带出处。当用户说\"振铃尖峰会不会击穿\"\"snubber 电阻怎么算\"\"自举电阻降振铃代价多少\"\"IDRIVE 调多大 EMI 达标\"\"探头地线影响读数吗\"时使用。不做模拟波形自动判读（需示波器人工看波形），不接仪器不联网；非实测 IDRIVE 档位标 UNVERIFIED 不外推。"
license: "MIT"
metadata:
  author: "fangcun"
  version: "1.0.0"
  display_name: "开关节点振铃与缓冲设计"
  display_name_en: "Switch-Node Ringing Analysis"
  examples_zh:
  - "25V 的 MOS 振铃到 22V 会不会击穿"
  - "100MHz 振铃、1nF 寄生电容，snubber 电阻选多少"
  - "IDRIVE 调 10mA EMI 能过吗"
---
# 开关节点振铃与缓冲设计

补的是栅极/开关节点**模拟波形有判据无工具**的缺口。公式和实测数据全部来自 TI 原厂应用报告。

## 30 秒上手

```bash
# 80% 电压裕度：25V 管峰值 22V → FAIL（允许 20V）
python scripts/ringing.py --calc voltage-margin --v-peak 22 --v-breakdown 25

# 寄生电感：Fp=100MHz, Cp=1nF → 2.533nH
python scripts/ringing.py --calc parasitic-L --fp 100e6 --cp 1e-9

# RC 缓冲：R_snub=1/(4πFpCp)，C_snub 取 0.5~2×Cp
python scripts/ringing.py --calc snubber-RC --fp 100e6 --cp 1e-9

# 缓冲损耗：½·C·V²·f
python scripts/ringing.py --calc snubber-loss --c-snub 1e-9 --v-swing 24 --f-sw 20000

# IDRIVE 与 EMI（TI SLVA714 实测档）
python scripts/ringing.py --calc idrive-emi --idrive 10
```

## 公式与出处（联网实取）

| 计算 | 公式 | 来源 |
|---|---|---|
| 电压裕度 | `Vpeak ≤ 0.8 × Vbreakdown` | TI SLPA010 §1（25V 管 ≤20V） |
| 寄生电感 | `L_P = 1/((2πF_P)²·C_P)` | TI SLPA010 step 2/3（按 LC 谐振物理定义复原） |
| 缓冲电阻 | `R_snub = 1/(4πF_P·C_P) = ½√(L_P/C_P)` | TI SLPA010 step 5 |
| 缓冲电容 | `C_snub = 0.5~2 × C_P` | TI SLPA010 step 4 |
| 缓冲损耗 | `P_snub = ½·C_snub·V²·F_SW` | TI SLPA010 |
| IDRIVE-EMI | 10/20mA → 35/65/160MHz 峰值 <0 dBμV/m；200/400mA → 28/12 | TI SLVA714 Table 2-2（CISPR 25 实测） |

URL：
- `http://www.ti.com/lit/an/slpa010/slpa010.pdf`
- `https://www.ti.com.cn/cn/lit/an/zhca637/zhca637.pdf`
- `https://ti.com/lit/SLVA714`

## 一个资料陷阱（实测踩到）

SLPA010 在 PDF→文本转换时，`L_P = 1/((2πF_P)²·C_P)` 的**平方丢失**，变成 `1/(2πF_P·√C_P)`。照抄会得到荒谬的 50329nH（正确 2.533nH），且两条 R_snub 公式差 140 倍。本技能按 **LC 谐振物理定义复原**，并用自洽性测试钉死：两种 R_snub 算法必须相等。

## 三条防坑

1. **测量方法决定读数**：短地线差分探头、尽量靠近器件；3 英寸标准地线会人为抬高振铃读数（SLPA010 §2 实测差 1.5~2.2V）。
2. **降振铃有代价**：自举/栅极电阻和降低 IDRIVE 都能减小尖峰，但增加开关损耗——SLPA010 明确要平衡峰值振铃与功率损耗。
3. **非实测 IDRIVE 档位不外推**：EMI 强依赖布局，只给最近实测档参考，标 UNVERIFIED。

## 边界

不做模拟波形自动判读——振铃波形仍需示波器人工看；本工具只做基于实测参数（Fp/Cp/Vpeak）的量化计算与判据。栅极振铃的根因排查见 `embedded-foc-diagnose` 决策树 power-stage。

## 复核命令

```bash
python -m pytest -q    # 7 passed
```

变异测试：把 L_P 公式恢复成"丢平方"错误版 → 2 项测试 FAIL（含两公式自洽性），md5 还原。

## 版本记录

| 版本 | 日期 | 变更 |
|---|---|---|
| 1.0.0 | 2026-12-09 | 首发。5 个计算入口，公式来自 TI SLPA010/SLVA714；修正 PDF 文本转换丢平方的资料陷阱；7 项测试 + 变异测试 |
