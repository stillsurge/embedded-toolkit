# -*- coding: utf-8 -*-
"""cad-drawing-convert 的不变量：正文写的命令必须真存在，依赖声明必须对得上。"""
import io
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEXT = io.open(os.path.join(ROOT, "SKILL.md"), encoding="utf-8").read()
ENTRY = os.path.join(ROOT, "scripts", "cad_convert.py")


def help_text():
    p = subprocess.run([sys.executable, ENTRY, "--help"], cwd=ROOT,
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    return (p.stdout or "") + (p.stderr or "")


def test_entry_exists_and_help_runs():
    assert os.path.isfile(ENTRY), "入口脚本不存在"
    out = help_text()
    assert "dxf2pdf" in out, "help 里没有 dxf2pdf，入口可能坏了"


def package_text():
    """SKILL.md + references/ 全文。

    2026-12-02 拆命令进 references 后，断言改为守「整包」：
    文档里写过的子命令必须真存在，无论写在哪一册。
    """
    parts = [TEXT]
    ref = os.path.join(ROOT, "references")
    if os.path.isdir(ref):
        for f in sorted(os.listdir(ref)):
            if f.endswith(".md"):
                parts.append(io.open(os.path.join(ref, f), encoding="utf-8").read())
    return "\n".join(parts)


def test_documented_commands_exist():
    """文档里写的子命令必须真在 help 里，否则用户照抄就报错"""
    out = help_text()
    pkg = package_text()
    cmds = set(re.findall(r"cad_convert\.py\s+([a-z][a-z0-9]{2,})", pkg))
    assert cmds, "整包没有给出任何 cad_convert.py 子命令示例"
    missing = [c for c in cmds if c not in out]
    assert not missing, "文档写了但工具里没有的子命令: %s" % missing
    # 主文档必须能把人指向分册，否则命令等于藏起来了
    assert "references/commands.md" in TEXT, "主文档没有指向命令分册"


def test_core_conversions_listed():
    """核心转换能力不能被删"""
    out = help_text()
    for c in ("dxf2pdf", "dxf2svg", "dxfinfo", "pdfmerge"):
        assert c in out, "缺核心子命令 %s" % c


def test_dependency_declared():
    """用了 ezdxf 就必须在 compatibility 里说清楚"""
    assert "ezdxf" in TEXT, "正文/依赖声明里没提 ezdxf"
    src = io.open(ENTRY, encoding="utf-8", errors="replace").read()
    if "ezdxf" in src:
        assert "ezdxf" in TEXT, "脚本 import 了 ezdxf，但文档没写这条依赖"


def test_boundary_present():
    assert "不用于：" in TEXT, "缺边界声明"


def test_selftest_runs_without_third_party_deps():
    p = subprocess.run([sys.executable, ENTRY, "--selftest"], cwd=ROOT,
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    assert p.returncode == 0, f"--selftest 失败: {p.stdout}\n{p.stderr}"
    assert '"selftest": "ok"' in p.stdout


def test_command_index_table_uses_real_subcommands():
    """主文档索引表里的子命令名必须是脚本真实子命令（防 merge/diff/pdf2docx 伪名回归）。"""
    help_out = help_text()
    real_cmds = set()
    for ln in help_out.splitlines():
        m = re.match(r"^\s{2}([a-z][a-z0-9]{2,})\s{2,}\S", ln)
        if m:
            real_cmds.add(m.group(1))
    sec = TEXT.split("## 命令索引", 1)[1].split("##", 1)[0]
    bad = []
    for ln in sec.splitlines():
        if not ln.startswith("|"):
            continue
        cells = [c.strip() for c in ln.strip("|").split("|")]
        if len(cells) < 2:
            continue
        toks = re.findall(r"`([a-z][a-z0-9]{2,})`", cells[1])
        for t in toks:
            if t not in real_cmds:
                bad.append(t)
    assert not bad, f"索引表写了不存在的子命令: {bad}"


def test_pdfmerge_directory_modes_and_self_exclusion():
    """目录合并支持位置参数/--directory/旧 -d 非整数目录兼容，且重跑不把产物再合进去。"""
    import tempfile
    try:
        from pypdf import PdfWriter, PdfReader
    except ImportError:
        return  # 无 pypdf 环境只验纯标准库自检，合并逻辑由带依赖环境验证
    with tempfile.TemporaryDirectory(prefix="cad_pdfmerge_test_") as td:
        src_dir = os.path.join(td, "图纸目录")
        os.makedirs(src_dir)
        for name in ("b.pdf", "a.pdf"):
            w = PdfWriter()
            w.add_blank_page(width=595, height=842)
            with open(os.path.join(src_dir, name), "wb") as f:
                w.write(f)

        def page_count(path):
            return len(PdfReader(path).pages)

        # 1) 位置参数目录，默认输出在目录内
        p = subprocess.run([sys.executable, ENTRY, "pdfmerge", src_dir], cwd=td,
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        assert p.returncode == 0, p.stdout + p.stderr
        out_default = os.path.join(src_dir, f"合并_{os.path.basename(src_dir)}.pdf")
        assert page_count(out_default) == 2, "默认合并应为 2 页"

        # 2) 重跑同一命令：产物不得把自己再合进去（仍须 2 页而非 4 页）
        p2 = subprocess.run([sys.executable, ENTRY, "pdfmerge", src_dir], cwd=td,
                            capture_output=True, text=True, encoding="utf-8", errors="replace")
        assert p2.returncode == 0 and page_count(out_default) == 2, "重跑合并页数发生翻倍！"

        # 3) --directory 显式指定 + 输出到目录外
        out_ext = os.path.join(td, "explicit.pdf")
        p3 = subprocess.run([sys.executable, ENTRY, "pdfmerge", "--directory", src_dir, "-o", out_ext], cwd=td,
                            capture_output=True, text=True, encoding="utf-8", errors="replace")
        assert p3.returncode == 0 and page_count(out_ext) == 2, p3.stdout + p3.stderr

        # 4) 旧误写 pdfmerge -d <非整数目录> 兼容转目录并给提示
        out_legacy = os.path.join(td, "legacy.pdf")
        p4 = subprocess.run([sys.executable, ENTRY, "pdfmerge", "-d", src_dir, "-o", out_legacy], cwd=td,
                            capture_output=True, text=True, encoding="utf-8", errors="replace")
        assert p4.returncode == 0 and page_count(out_legacy) == 2, p4.stdout + p4.stderr
        assert "[INFO]" in p4.stdout, "旧 -d 目录写法应给出提示"


def test_find_cjk_font_honors_env_override():
    import importlib.util
    import tempfile
    spec = importlib.util.spec_from_file_location("cad_convert_mod", ENTRY)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    old = os.environ.get("CAD_CJK_FONT")
    with tempfile.TemporaryDirectory(prefix="cad_font_test_") as td:
        fake_font = os.path.join(td, "my_cjk_font.ttf")
        open(fake_font, "wb").write(b"fake-font-header")
        try:
            os.environ["CAD_CJK_FONT"] = fake_font
            got = mod._find_cjk_font()
            assert got is not None and str(got) == fake_font, f"未优先采用 CAD_CJK_FONT: {got}"
        finally:
            if old is None:
                os.environ.pop("CAD_CJK_FONT", None)
            else:
                os.environ["CAD_CJK_FONT"] = old


if __name__ == "__main__":
    for _name in sorted(n for n in list(globals()) if n.startswith("test_")):
        globals()[_name]()
        print("[PASS]", _name)
    print("all tests passed")
