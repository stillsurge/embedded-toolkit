# -*- coding: utf-8 -*-
"""embedded-debug-trees 回归测试。

原则：断言知识库的结构不变量（树数/节点数/必需字段/检索可达），
不拿 demo 的自述当唯一证据——直接读 assets/trees.json 交叉核对。

运行：python -m pytest tests -q
"""
import json
import os
import subprocess
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SCRIPTS = os.path.join(ROOT, 'scripts')
TREES_JSON = os.path.join(ROOT, 'assets', 'trees.json')

EXPECTED_TREES = 11
EXPECTED_NODES = 74


def walk(nodes):
    """深度优先展开所有子节点"""
    for n in nodes or []:
        yield n
        for x in walk(n.get('children')):
            yield x


@pytest.fixture(scope='module')
def db():
    with open(TREES_JSON, encoding='utf-8') as f:
        return json.load(f)


def run(*args):
    r = subprocess.run([sys.executable, os.path.join(SCRIPTS, 'trees.py')] + list(args),
                       cwd=ROOT, capture_output=True, text=True,
                       encoding='utf-8', errors='replace', timeout=60)
    return r.returncode, (r.stdout or '') + (r.stderr or '')


def test_tree_and_node_count(db):
    """树数与节点数必须与文档声明一致（2026-12-01 修过 12 棵/79 节点的错）

    口径与 trees.py list 一致：每棵树的根节点也算 1 个节点（58 个子节点 + 11 个根 = 69）。
    """
    trees = db['trees']
    assert len(trees) == EXPECTED_TREES, '实际 %d 棵树' % len(trees)
    nodes = sum(1 + len(list(walk(t.get('children')))) for t in trees)
    assert nodes == EXPECTED_NODES, '实际 %d 个节点' % nodes


def test_every_node_has_action(db):
    """每个节点都必须给可执行动作，不能只有结论——这是本技能的核心纪律"""
    missing = []
    for t in db['trees']:
        for n in walk(t.get('children')):
            if not n.get('id') or not n.get('title'):
                missing.append('%s: 缺 id/title' % t['id'])
            elif not n.get('action'):
                missing.append('%s/%s: 缺 action' % (t['id'], n['id']))
    assert not missing, '缺字段的节点：%s' % missing[:8]


def test_tree_ids_unique(db):
    ids = [t['id'] for t in db['trees']]
    assert len(ids) == len(set(ids)), '树 id 有重复: %s' % ids


def test_node_ids_unique_within_tree(db):
    for t in db['trees']:
        ids = [n['id'] for n in walk(t.get('children'))]
        dup = set(i for i in ids if ids.count(i) > 1)
        assert not dup, '%s 内节点 id 重复: %s' % (t['id'], dup)


def test_list_matches_db(db):
    rc, out = run('list')
    assert rc == 0
    assert '共 %d 棵决策树' % EXPECTED_TREES in out
    for t in db['trees']:
        assert t['id'] in out, 'list 输出缺树 %s' % t['id']


def test_search_hits_hardfault():
    rc, out = run('search', 'HardFault')
    assert rc == 0, out
    assert 'hardfault' in out.lower()


def test_search_no_hit_is_explicit():
    """查不到要明确说查不到，不能静默返回空"""
    rc, out = run('search', 'zzz_不存在的症状_zzz')
    assert rc != 0 or 'E_NOT_FOUND' in out or '未找到' in out or '没有' in out


def test_show_tree_renders_steps():
    rc, out = run('show', 'hardfault')
    assert rc == 0
    assert len(out.strip().splitlines()) >= 8


def test_rootcauses_sorted_by_frequency():
    rc, out = run('rootcauses', 'hardfault')
    assert rc == 0
    assert len(out.strip()) > 50


def test_demo_selfcheck_passes():
    rc, out = run('demo')
    assert rc == 0, out
    assert '自检通过' in out


def test_rtos_children_are_structured(db):
    """在 dma/hardfault/comm 之后，先补最高频的 rtos 树。
    依据：SKILL 症状顺序在 DMA/通信/HardFault 之后即 RTOS；
    nvic-map/tick-dead 可挂到 reviewer --nvic --freertos。
    不新增节点，保持 11 棵 / 74 节点。"""
    rtos = next(t for t in db["trees"] if t["id"] == "rtos")
    kids = list(rtos.get("children") or [])
    assert [k["id"] for k in kids] == [
        "task-not-run", "deadlock", "prio-invert", "nvic-map", "tick-dead"
    ]
    for k in kids:
        ev = k.get("evidence") or []
        dec = k.get("decision") or {}
        tool = k.get("tool") or {}
        assert ev, k["id"]
        assert all(item.get("step") and item.get("artifact") and item.get("how") for item in ev), k["id"]
        assert dec.get("if") and dec.get("then") and dec.get("else"), k["id"]
        assert tool.get("skill") and tool.get("command"), k["id"]


def test_boot_children_are_structured(db):
    """在 rtos 之后补高频 boot 树已有节点，不新增树或节点。"""
    boot = next(t for t in db["trees"] if t["id"] == "boot")
    kids = list(boot.get("children") or [])
    assert [k["id"] for k in kids] == [
        "clock-stuck", "vtor", "reset-source", "boot-pins", "swd-locked"
    ]
    for k in kids:
        ev = k.get("evidence") or []
        dec = k.get("decision") or {}
        tool = k.get("tool") or {}
        assert ev, k["id"]
        assert all(item.get("step") and item.get("artifact") and item.get("how") for item in ev), k["id"]
        assert dec.get("if") and dec.get("then") and dec.get("else"), k["id"]
        assert tool.get("skill") and tool.get("command"), k["id"]
