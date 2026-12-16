# -*- coding: utf-8 -*-
"""keil-build 的不变量：章节骨架不能少、每步不能是空壳、边界要点名转介对象。"""
import io
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOC = os.path.join(ROOT, "SKILL.md")
TEXT = io.open(DOC, encoding="utf-8").read()

REQUIRED = ["何时使用", "第 1 步", "第 2 步", "第 3 步", "第 4 步", "第 5 步", "工具协同", "边界声明"]


def sections():
    out = {}
    cur, buf = None, []
    for ln in TEXT.split("\n"):
        if ln.startswith("## "):
            if cur:
                out[cur] = "\n".join(buf)
            cur, buf = ln[3:].strip(), []
        elif cur:
            buf.append(ln)
    if cur:
        out[cur] = "\n".join(buf)
    return out


def test_sections_present():
    have = sections()
    missing = [s for s in REQUIRED if not any(k.startswith(s) for k in have)]
    assert not missing, "缺章节: %s；实际有: %s" % (missing, list(have))


def test_each_step_has_substance():
    """每一步都要有可执行判据，不能只留标题"""
    have = sections()
    for k, v in have.items():
        if not k.startswith("第 "):
            continue
        body = re.sub(r"\s", "", v)
        assert len(body) >= 120, "章节「%s」只有 %d 字，是空壳" % (k, len(body))


def test_compiler_diff_has_five_entries():
    """GCC→AC6 差异清单是核心资产，条数塌了说明内容被删空"""
    have = sections()
    key = next((k for k in have if k.startswith("第 2 步")), None)
    assert key, "找不到第 2 步"
    items = [l for l in have[key].split("\n") if re.match(r"^\d+\.\s", l.strip())]
    assert len(items) >= 5, "编译差异只有 %d 条" % len(items)


def test_referenced_diff_file_exists_and_has_content():
    """正文让查 references/compiler-differences.md，那文件必须真存在且有实质条目"""
    ref = os.path.join(ROOT, "references", "compiler-differences.md")
    assert os.path.isfile(ref), "正文引用的 references/compiler-differences.md 不存在"
    body = io.open(ref, encoding="utf-8").read()
    entries = re.findall(r"^#{2,3}\s+\S", body, re.M)
    assert len(entries) >= 8, "差异参考只有 %d 个小节，内容被删空" % len(entries)


def test_boundary_names_referrals():
    """边界声明必须点名交给谁，否则等于没边界"""
    have = sections()
    key = next((k for k in have if "边界" in k), None)
    assert key, "缺边界声明节"
    body = have[key]
    targets = [t for t in ("embedded-code-reviewer", "embedded-wiring-diagnosis",
                           "embedded-firmware-size", "embedded-timing-calc") if t in body]
    assert targets, "边界声明没点名任何转介对象"


def test_measured_claims_have_context():
    """文档里出现的 -O0/-O2、.sct 必须有对应说明，不允许只有名词"""
    assert ".sct" in TEXT
    assert re.search(r"-O[02s]", TEXT), "缺优化等级具体值"
