# -*- coding: utf-8 -*-
"""EMC 整改案例库与端口—条款矩阵测试（不含法定限值数字 + 来源三要素门禁）。"""
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "scripts"))

import emc_case_port as ECP  # noqa: E402


def test_case_library_evidence_levels_and_masterplan_stats_cited():
    db = json.load(io.open(ECP.CASES_DB, encoding="utf-8"))
    assert len(db["cases"]) >= 8
    levels = {c["evidenceLevel"] for c in db["cases"]}
    assert levels <= {"[基线]", "[自述]"}
    re_cases = ECP.query_cases(db, "RE")
    assert len(re_cases) == 1 and re_cases[0]["category"] == "RE"
    assert ECP.main(["cases", "--category", "RE"]) == 0


def test_port_template_has_zero_limit_numbers_and_selftest():
    out = ECP.main(["--selftest"])
    assert out == 0
    t = ECP.build_port_template(["power_ac", "signal_io"])
    assert t["rowCount"] > 0 and all(r["limitValue"] is None for r in t["rows"])
    # 静态保证：生成脚本源码里不给 limitValue 赋默认数字
    src = io.open(os.path.join(ROOT, "scripts", "emc_case_port.py"), encoding="utf-8").read()
    assert '"limitValue": 4' not in src and '"limitValue": 0,' not in src


def test_port_verify_unverified_vs_sourced_and_missing_source(tmp_path):
    tmpl = ECP.build_port_template(["power_ac"])
    v0 = ECP.verify_port_matrix(tmpl)
    assert v0["summary"]["errors"] == 0 and len(v0["unverified"]) == tmpl["rowCount"]

    good = {"rows": [{"portType": "power_ac", "testItem": "CE", "limitValue": 46.0, "limitUnit": "dBuV",
                      "standardClause": "示例条款号（仅测试结构）", "sourcePage": 12, "performanceCriterion": "A"}]}
    vg = ECP.verify_port_matrix(good)
    assert vg["summary"]["errors"] == 0 and vg["filledLimitCount"] == 1 and vg["unverified"] == []

    missing_src = {"rows": [{"portType": "power_ac", "testItem": "CE", "limitValue": 46.0, "limitUnit": "dBuV"}]}
    vm = ECP.verify_port_matrix(missing_src)
    assert vm["summary"]["errors"] == 1 and vm["errors"][0]["code"] == "EMC-LIMIT-UNSOURCED"

    bool_row = {"rows": [{"portType": "power_ac", "testItem": "CE", "limitValue": True, "limitUnit": "dBuV",
                          "standardClause": "X", "sourcePage": 1}]}
    vb = ECP.verify_port_matrix(bool_row)
    assert vb["summary"]["errors"] == 1 and vb["errors"][0]["code"] == "EMC-LIMIT-BAD-NUMBER"

    # CLI exit code check on bad matrix
    bad_p = tmp_path / "bad.json"
    bad_p.write_text(json.dumps(missing_src), encoding="utf-8")
    assert ECP.main(["port-verify", "--matrix", str(bad_p)]) == 1
