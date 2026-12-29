# EMC 预一致性与整改量产门禁（`hw-emc-precompliance`）

**作用**：EMC 预一致性：λ/20 缝隙门槛、八类测试排查顺序、整改可量产门禁与标准核对清单。

当前版本 **1.0.0**。

## 用法

```bash
python scripts/emc_precheck.py --selftest
python scripts/emc_precheck.py slit --length-mm 15 --freq-mhz 1000 6000
python scripts/emc_precheck.py triage --category RE
python scripts/emc_precheck.py remedy-check --plan examples/remedy_hand_mod.json
python scripts/emc_precheck.py standard --part GB/T18268.1-2025 --scope all
```

## 实测记录

- `slit --length-mm 15 --freq-mhz 1000 6000` → rc=0；1 GHz 门槛 14.9896 mm（比值 1.001，`exceedsLambda20=true`），6 GHz 门槛 2.4983 mm（比值 6.004，`exceedsLambda20=true`）。
- λ/20 数值与整改门禁经本地脚本测试覆盖；统计背景比例为经验分布，不作本板根因概率。

## 边界

- 不出具法定认证通过结论，不内置或编造 GB/T 18268.1 等标准的法定限值数字（`limitValue` 保持 null）。
- 不替代正式认证实验室测试，不做 SI/PI 电磁场数值仿真。
- RE/CE 失败项统计占比只是经验背景分布，不等于本板根因概率；λ/20 只是几何经验门槛，实际屏蔽效能还受缝隙形状与搭接影响。
