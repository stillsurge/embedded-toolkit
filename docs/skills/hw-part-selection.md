# 元器件选型替代与低功耗预算核对（`hw-part-selection`）

**作用**：替代料封装/脚序/参数余量/库存生命周期核对，兼低功耗平均电流与电池续航预算。

当前版本 **1.0.0**。

## 用法

```bash
python scripts/part_select.py --selftest
python scripts/part_select.py compare --ref examples/ref_transistor.json --cand examples/cand_ok.json
python scripts/part_select.py compare --ref examples/ref_transistor.json --cand examples/cand_pin_swap.json
python scripts/part_select.py budget-current --profile examples/budget_wakeup_overrun.json
```

## 实测记录

- `compare --ref ref_transistor.json --cand cand_pin_swap.json` → rc=1，`selectionStatus=reject`，`P-PIN-FUNC-MAP` ERROR（引脚 2 参考 E / 候选 C，引脚 3 参考 C / 候选 E）；参数 `vceo`、`vcesat` 均 PASS。
- `budget-current --profile budget_wakeup_overrun.json` → rc=1，总平均电流 519.441 µA（其中静态上拉支路 1.3636 µA，占 0.26%），3 年目标上限 26.618 µA，估算寿命 0.154 年，`meetsLifeBudget=false`。

## 边界

- 不替代原厂 datasheet 逐字核对与实物验证，不做完整热仿真或电磁场仿真。
- 不联网实时拉取分销商库存与价格，只核对你提供的 stock 数值。
- `pin_map` 未给齐时不能确认字母键控封装（如 SOT-23 三极管）脚序等价；批次一致性只核输入字段，不做实物标签核验。
