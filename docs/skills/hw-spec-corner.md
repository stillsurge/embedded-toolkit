# 设计前规格与 corner 输入核对（`hw-spec-corner`）

**作用**：设计前规格与 corner 参数契约核对：区间倒置、缺单位/来源、必需维度缺失。

当前版本 **1.0.0**。

## 用法

```bash
python scripts/spec_lint.py --selftest
python scripts/spec_lint.py check --spec examples/valid_spec.json
python scripts/spec_lint.py check --spec <规格> --strict   # WARN / unverified 也返回 1
```

## 实测记录

- `check --spec examples/invalid_range_spec.json` → rc=1，`status=FAIL`，2 个 ERROR：`SPC-RANGE-INVERTED`（vin_dc min 32.0 > max 18.0）、`SPC-REQUIRED-ROLE-MISSING`（缺 temperature 角色）。
- 同时列 2 条 unverified：未声明负载瞬态约束（role=transient）与寿命/任务剖面约束（role=lifetime），不冒充全绿。

## 边界

- 不做跨单位自动换算、不联网查询元器件库存与价格、不替代 datasheet 逐字核对。
- 不替工程师拍板设计指标，不做电路/PCB 设计签核。
- 只做静态 JSON 参数契约核对；跨参数耦合约束（如电压升高时最大电流须降额）不在规则内，须人工补充评审。
