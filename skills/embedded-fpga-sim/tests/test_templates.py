# -*- coding: utf-8 -*-
"""embedded-fpga-sim 回归测试。

覆盖重点：模板文件齐全、DUT 与 tb 能编译通过（有 iverilog 时真编，否则跳）、
tb 能实际跑出仿真结果。

运行：python -m pytest tests -q
"""
import os
import glob
import shutil
import subprocess

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
TPL = os.path.join(ROOT, 'templates')
@pytest.fixture(autouse=True)
def _clean_vcd():
    """仿真会在模板目录生成 *.vcd；跑完清掉，别把产物混进技能资产。"""
    yield
    for d in (TPL, ROOT):
        for f in glob.glob(os.path.join(d, "*.vcd")):
            try:
                os.remove(f)
            except OSError:
                pass


IVERILOG = shutil.which('iverilog')
VVP = shutil.which('vvp')

# (DUT 文件..., tb 文件)
CASES = [
    (['counter.v'], 'tb_counter.v'),
    (['fifo.v'], 'tb_fifo.v'),
    (['uart_tx.v', 'uart_rx.v'], 'tb_uart.v'),
    (['uart_tx.v'], 'tb_uart_tx.v'),   # 只验发送端，回环失败时用来二分
    (['spi_slave.v'], 'tb_spi.v'),
    (['fsm.v'], 'tb_fsm.v'),
    ([], 'tb_cdc.v'),
]


def test_template_files_present():
    for f in ('counter.v', 'fifo.v', 'uart_rx.v', 'uart_tx.v', 'spi_slave.v', 'fsm.v',
              'tb_counter.v', 'tb_fifo.v', 'tb_uart.v', 'tb_uart_tx.v',
              'tb_spi.v', 'tb_cdc.v', 'tb_fsm.v'):
        assert os.path.isfile(os.path.join(TPL, f)), '缺模板 %s' % f


def test_module_name_matches_filename():
    """模块名与文件名不一致会让人 example 化时找不到 DUT"""
    for f in os.listdir(TPL):
        if not f.endswith('.v') or f.startswith('tb_'):
            continue
        src = open(os.path.join(TPL, f), encoding='utf-8', errors='replace').read()
        expect = f[:-2]
        assert 'module %s' % expect in src, '%s 里没有 module %s' % (f, expect)


@pytest.mark.skipif(not IVERILOG, reason='本机无 iverilog')
@pytest.mark.parametrize('duts,tb', CASES, ids=[c[1] for c in CASES])
def test_compile(tmp_path, duts, tb):
    out = str(tmp_path / 'a.vvp')
    args = [IVERILOG, '-t', 'null', '-o', out] + duts + [tb]
    r = subprocess.run(args, cwd=TPL, capture_output=True, text=True,
                       encoding='utf-8', errors='replace', timeout=120)
    assert r.returncode == 0, '%s 编译失败:\n%s' % (tb, (r.stderr or '')[:800])


@pytest.mark.skipif(not (IVERILOG and VVP), reason='本机无 iverilog/vvp')
def test_tb_runs_and_reports(tmp_path):
    """至少有一个 tb 能真跑出 $finish 之外的输出，证明仿真链路可用

    vvp 的 cwd 用 tmp_path 而不是模板目录：tb 里的 $dumpfile 会写 VCD，
    写到技能目录里一旦被杀毒/索引进程占用就会偶发失败（2026-12-02 见过一次）。
    """
    out = str(tmp_path / 'fifo.vvp')
    subprocess.run([IVERILOG, '-o', out, 'fifo.v', 'tb_fifo.v'], cwd=TPL,
                   capture_output=True, timeout=120)
    r = subprocess.run([VVP, out], cwd=str(tmp_path), capture_output=True, text=True,
                       encoding='utf-8', errors='replace', timeout=120)
    assert r.returncode == 0
    assert len((r.stdout or '').strip()) > 0


@pytest.mark.skipif(not (IVERILOG and VVP), reason='本机无 iverilog/vvp')
def test_fsm_tb_reports_pass(tmp_path):
    """fsm tb 必须真跑出 PASS（状态机模板不是摆设）"""
    out = str(tmp_path / 'fsm.vvp')
    r = subprocess.run([IVERILOG, '-o', out, 'fsm.v', 'tb_fsm.v'], cwd=TPL,
                       capture_output=True, text=True, encoding='utf-8',
                       errors='replace', timeout=120)
    assert r.returncode == 0, (r.stderr or '')[:800]
    r = subprocess.run([VVP, out], cwd=str(tmp_path), capture_output=True, text=True,
                       encoding='utf-8', errors='replace', timeout=120)
    assert 'PASS' in (r.stdout or ''), (r.stdout or '')[-800:]


@pytest.mark.skipif(not (IVERILOG and VVP), reason='本机无 iverilog/vvp')
def test_fsm_tb_catches_missing_illegal_state_recovery(tmp_path):
    """变异测试：把 default 的非法态回收删掉，tb 必须报 FAIL。

    这条断言的意义：证明第 3 条（非法态注入）不是走过场——没有它，
    变异体照样"跑完没报错"，而这正是仿真骗人的典型形态。
    """
    src = open(os.path.join(TPL, 'fsm.v'), encoding='utf-8').read()
    mut = src.replace("state <= S_IDLE;\n                    busy  <= 1'b0;\n",
                      "state <= state;\n                    busy  <= 1'b0;\n")
    assert mut != src, '变异点没匹配上，测试本身失效'
    mp = tmp_path / 'fsm_mut.v'
    mp.write_text(mut, encoding='utf-8')
    out = str(tmp_path / 'mut.vvp')
    r = subprocess.run([IVERILOG, '-o', out, 'tb_fsm.v', str(mp)], cwd=TPL,
                       capture_output=True, text=True, encoding='utf-8',
                       errors='replace', timeout=120)
    assert r.returncode == 0, (r.stderr or '')[:800]
    r = subprocess.run([VVP, out], cwd=str(tmp_path), capture_output=True, text=True,
                       encoding='utf-8', errors='replace', timeout=120)
    assert 'FAIL' in (r.stdout or ''), '变异体没被抓到：断言形同虚设\n' + (r.stdout or '')[-500:]


@pytest.mark.skipif(not (IVERILOG and VVP), reason='本机无 iverilog/vvp')
class TestUartTx:
    """uart_tx 单端断言 + 变异。

    回环 tb 只能告出「收不对」，分不清发送端还是接收端；这一组专门钉发送端。
    """

    def _run(self, tmp_path, dut):
        out = str(tmp_path / 'tx.vvp')
        r = subprocess.run([IVERILOG, '-g2012', '-o', out, 'tb_uart_tx.v', dut], cwd=TPL,
                           capture_output=True, text=True, encoding='utf-8',
                           errors='replace', timeout=120)
        assert r.returncode == 0, (r.stderr or '')[:800]
        return subprocess.run([VVP, out], cwd=str(tmp_path), capture_output=True, text=True,
                              encoding='utf-8', errors='replace', timeout=120)

    def test_reports_pass(self, tmp_path):
        r = self._run(tmp_path, 'uart_tx.v')
        assert 'PASS' in (r.stdout or ''), (r.stdout or '')[-600:]

    @pytest.mark.parametrize('label,old,new', [
        ('MSB先出', 'tx <= sh[0];', 'tx <= sh[7];'),
        ('数据位少一位', 'if (cnt_bit == 9) begin', 'if (cnt_bit == 8) begin'),
        ('位宽多一拍', 'else if (cnt_div == BIT_CYC - 1) begin',
                       'else if (cnt_div == BIT_CYC) begin'),
        ('busy恒0', 'assign busy = (cnt_bit != 0);', "assign busy = 1'b0;"),
    ])
    def test_mutation_is_caught(self, tmp_path, label, old, new):
        """每个变异体都必须让 tb 报 FAIL，否则对应断言是摆设。"""
        src = open(os.path.join(TPL, 'uart_tx.v'), encoding='utf-8').read()
        assert old in src, '变异点 %s 没匹配上，测试本身失效' % label
        mp = tmp_path / ('mut_%s.v' % abs(hash(label)))
        mp.write_text(src.replace(old, new, 1), encoding='utf-8')
        r = self._run(tmp_path, str(mp))
        assert 'FAIL' in (r.stdout or ''), '%s 变异没被抓到\n%s' % (label, (r.stdout or '')[-500:])
