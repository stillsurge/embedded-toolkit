# 嵌入式代码审查 CI 模板（NVIC / DMA 门禁）

把 `embedded-code-reviewer` 放到仓库里（或改 `REVIEWER` 路径），然后：

1. 首次生成基线并提交：
   ```bash
   python <REVIEWER>/scripts/ci_scan.py --dir ./Core --baseline ci/embedded-baseline.json --update-baseline
   git add ci/embedded-baseline.json
   ```
2. 之后 CI 只拦新增的 `medium` 及以上问题；退出码 0=通过、1=有新增、2=用法错误。
3. 行号经常变动时用 `--match file`；想把逐文件通用规则也纳入时加 `--all-rules`。

模板：
- `github-actions.yml`
- `gitlab-ci.yml`

注意：基线是“已知问题清单”，不是全量忽略。更新基线时应在 PR 里单独 review 基线 diff。
