# 现场失效 FA 与 8D 证据闭环（`hw-fa-8d`）

**作用**：现场失效 8D 证据链核验与返修 CSV 失效模式 Pareto、批次聚类候选。

当前版本 **1.0.0**。

## 用法

```bash
python scripts/fa8d_check.py --selftest
python scripts/fa8d_check.py lint --report examples/valid_8d.json
python scripts/fa8d_check.py cluster --csv examples/field_returns.csv --min-lot-count 2
```

## 实测记录

- `lint --report examples/valid_8d.json` → rc=0，`status=COMPLETE_STRUCTURAL_ONLY`，`errorCount=0`（仅结构核验，不等于根因已物理证实）。
- `cluster --csv examples/field_returns.csv` → rc=0，6 条记录：连接器接触不良 4 条（share 0.6667）、外壳划伤 1 条、屏幕背光不均 1 条；候选簇 `L202611-A` 3 条（J1 / rev B）；无 shipped 列 → unverified 明确禁止把 share 当现场故障率。

## 边界

- 不做物理失效切片/SEM 实验判定，不把样本内占比冒充全量现场故障率。
- 不替质量负责人签核根因，不作法定召回范围决定，不生成产线测试规范。
- 聚类维度固定按 `failure_mode` 与 `(failure_mode, lot)`，不做多变量统计回归；`shipped` 列由调用方保证非重复汇总口径。
