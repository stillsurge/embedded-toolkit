# 芯片勘误与硅版本核对（`hw-errata-check`）

**作用**：按型号与硅版本查芯片勘误、扫代码触发模式、导入原厂勘误表校验。

当前版本 **1.0.0**。

## 用法

```bash
python scripts/errata_check.py --selftest
python scripts/errata_check.py query --chip ESP32-C6 --rev 1
python scripts/errata_check.py scan --code examples/esp32p4_crypto.c --chip ESP32-P4 --rev 1
python scripts/errata_check.py validate --db examples/full_errata_db.json
```

## 实测记录

- `query --chip ESP32-C6 --rev 1` → rc=0，`revisionRequired=false`，命中 1 条 `CPU-206`（critical，APPLICABLE）；另有 1 条 `CLK-8588` 落在 `broadScopeUnconfirmed`（芯片型号范围未确认）。
- 不给 `--rev` 时全部条目标 `REVISION_REQUIRED`，不替用户假设硅版本。

## 边界

- 不替代芯片原厂最新 Errata Sheet 的逐条全量核对，不保证代码无 bug；不做 SVD 字段合法性核验（归 `embedded-register-verify`）。
- 内置种子库仅 7 条且尚未回原厂 PDF 逐条复核；另有 28 条 `official_pdf_verified` 条目来自固定版本文档，厂商后续可能发新版。
- 代码扫描只识别配置的触发模式，静态匹配可能漏报或误报；命中只代表出现关键词，不代表实际触发勘误条件。
