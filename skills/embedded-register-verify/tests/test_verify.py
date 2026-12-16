# -*- coding: utf-8 -*-
"""embedded-register-verify 回归测试。

覆盖重点：演示芯片的三桶结果可复现（报 3 / 未判定 0 / 通过 5）、
E01–E13 规则表完整、错误输入必须给可执行提示、只读寄存器写入必须被抓。

运行：python -m pytest tests -q
"""
import os
import re
import subprocess
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SCRIPT = os.path.join(ROOT, 'scripts', 'verify.py')
DEMO_C = os.path.join(ROOT, 'examples', 'verify_demo.c')


def run(*args):
    r = subprocess.run([sys.executable, SCRIPT] + list(args), cwd=ROOT,
                       capture_output=True, text=True, encoding='utf-8',
                       errors='replace', timeout=120)
    return r.returncode, (r.stdout or '') + (r.stderr or '')


def test_demo_selfcheck():
    rc, out = run('demo')
    assert rc == 0, out
    assert '自检通过' in out


def test_check_demo_three_buckets():
    """三桶计数必须稳定：报 3（E03×1 + E10×2）/ 未判定 0 / 通过 5

    退出码 1 表示「有问题」而非执行失败（供 CI 门禁），这里只校验输出口径。
    """
    rc, out = run('check', DEMO_C, '--demo')
    assert rc in (0, 1), out
    assert '8 处寄存器写入' in out
    assert '报 3' in out
    assert '未判定 0' in out
    assert '通过 5' in out


def test_check_catches_readonly_write():
    rc, out = run('check', DEMO_C, '--demo')
    assert 'E10' in out and '只读' in out


def test_check_catches_unknown_bitfield_macro():
    rc, out = run('check', DEMO_C, '--demo')
    assert 'E03' in out


def test_rules_table_complete():
    rc, out = run('rules')
    assert rc == 0, out
    found = set(re.findall(r'E(\d{2})', out))
    assert found == {'%02d' % i for i in range(1, 14)}, '规则缺失: %s' % sorted(found)


def test_missing_path_is_explicit_error():
    rc, out = run('check', 'no_such_file.c', '--demo')
    assert rc != 0
    assert 'E_INPUT_INVALID' in out or '不存在' in out


def test_demo_data_is_announced():
    rc, out = run('check', DEMO_C, '--demo')
    assert '合成数据' in out or '演示芯片' in out


def test_clean_file_reports_no_issues(tmp_path):
    """干净文件不能报假警：只写合法的可写寄存器"""
    src = tmp_path / 'clean.c'
    src.write_text(
        '#include "demo.h"\n'
        'void f(void) {\n'
        '    GPIOA->MODER = 0x00000001;\n'
        '}\n', encoding='utf-8')
    rc, out = run('check', str(src), '--demo')
    assert '报 0' in out, out


def test_macro_alias_resolution():
    """真实 nRF 形态：NRF_GPIO->NRF_P0 别名链要能解析；PSELSCL->PSEL.SCL 标未判定。

    来源：本机 nRF52840 SDK 的 twi_hw_master.c 实测（2026-12-02）。
    """
    rc, out = run('check', 'tests/alias.c', '--svd', 'tests/alias.svd',
                  '--headers', 'tests/alias.h')
    assert rc == 0, out
    assert '报 0' in out, out
    assert '宏别名' in out and 'PSEL.SCL' in out, out
    assert 'E01' not in out and 'E02' not in out, out
