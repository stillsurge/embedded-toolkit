# -*- coding: utf-8 -*-
"""M1 / P0-1 回归：--strict 严格退出码与默认退出码区分未判定/WARN。"""
import json
import os
import subprocess
import sys
import tempfile
import unittest

SKILL_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


def run(args):
    return subprocess.run([sys.executable] + args, cwd=SKILL_DIR, capture_output=True, text=True, encoding="utf-8")


class TestStrictExitCode(unittest.TestCase):
    def test_warn_default_rc0_strict_rc1(self):
        base = json.load(open(os.path.join(SKILL_DIR, "examples/batch_clean.json"), encoding="utf-8"))
        base["items"][1]["mpn"] = "OTHER-MPN-999"
        fd, tmp = tempfile.mkstemp(suffix=".json", dir=os.environ.get("TMPDIR"))
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(base, f, ensure_ascii=False)
            a = ["scripts/batch_and_report.py", "batch", "--spec", tmp]
            d = run(a)
            self.assertEqual(d.returncode, 0, d.stdout)
            j = json.loads(d.stdout)
            self.assertGreater(j["summary"]["warnings"], 0)
            self.assertEqual(run(a + ["--strict"]).returncode, 1)
        finally:
            os.remove(tmp)

    def test_unverified_default_rc0_strict_rc1_and_clean_both0(self):
        base = json.load(open(os.path.join(SKILL_DIR, "examples/batch_clean.json"), encoding="utf-8"))
        del base["items"][0]["dateCode"]
        fd, tmp = tempfile.mkstemp(suffix=".json", dir=os.environ.get("TMPDIR"))
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(base, f, ensure_ascii=False)
            a = ["scripts/batch_and_report.py", "batch", "--spec", tmp]
            self.assertEqual(run(a).returncode, 0)
            self.assertEqual(run(a + ["--strict"]).returncode, 1)
        finally:
            os.remove(tmp)
        clean = ["scripts/batch_and_report.py", "batch", "--spec", "examples/batch_clean.json"]
        self.assertEqual(run(clean).returncode, 0)
        self.assertEqual(run(clean + ["--strict"]).returncode, 0)

if __name__ == "__main__":
    unittest.main()
