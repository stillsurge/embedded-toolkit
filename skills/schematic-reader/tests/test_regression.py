# -*- coding: utf-8 -*-
"""schematic-reader 回归测试（pytest 入口）。

两条线：
1. 内置 run_regression.py --quick 必须全绿（含坏文件矩阵、P0 静默吞错防线；安装目录同步与本机部署状态解耦，单元测试中跳过）；
2. 解析器 CLI 契约：--help 不崩、缺文件/坏文件必须非 0 退出并说清原因。

样例图纸（testdata/）不随仓库分发，缺样例时 run_regression 标 SKIP 而非 FAIL，
本测试因此不会因环境不同而红。

运行：python -m pytest tests -q
"""
import os
import subprocess
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SCRIPTS = os.path.join(ROOT, 'scripts')

PARSERS = ['un_mcp.py', 'netlist_json.py', 'pdf_probe.py', 'lceda_parse.py',
           'cadence_dat_parse.py', 'eagle_parse.py']


def run(args, timeout=300):
    r = subprocess.run([sys.executable] + args, cwd=ROOT, capture_output=True, text=True,
                       encoding='utf-8', errors='replace', timeout=timeout)
    return r.returncode, (r.stdout or '') + (r.stderr or '')


def test_builtin_regression_all_green():
    rc, out = run([os.path.join(SCRIPTS, 'run_regression.py'), '--quick', '--skip-deploy-check'])
    assert 'FAIL 0' in out, out[-3000:]
    assert rc == 0


@pytest.mark.parametrize('p', PARSERS)
def test_parser_help_ok(p):
    rc, out = run([os.path.join(SCRIPTS, p), '--help'])
    assert rc in (0, 2), '%s --help 崩了: %s' % (p, out[-400:])
    assert 'Traceback' not in out


def test_missing_file_exits_nonzero():
    rc, out = run([os.path.join(SCRIPTS, 'netlist_json.py'), 'nets', '/tmp/definitely_missing_9x.json'])
    assert rc != 0
    assert 'Traceback' not in out


def test_bad_json_exits_two(tmp_path):
    bad = tmp_path / 'bad.json'
    bad.write_text('{"foo": 1}', encoding='utf-8')
    rc, out = run([os.path.join(SCRIPTS, 'netlist_json.py'), 'nets', str(bad)])
    assert rc == 2, out
    assert 'Traceback' not in out


def test_unsupported_format_is_rejected_not_guessed():
    """不认识的文件扩展名必须明说，不许硬猜成某种格式"""
    rc, out = run([os.path.join(SCRIPTS, 'un_mcp.py'), 'overview', '/tmp/x.unknown_ext'])
    assert rc != 0
    assert 'Traceback' not in out
