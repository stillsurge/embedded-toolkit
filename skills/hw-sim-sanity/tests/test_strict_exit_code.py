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
    def test_unverified_default_rc0_but_strict_rc1(self):
        args = ["scripts/sim_sanity.py", "check", "--csv", "examples/wave_clean.csv"]
        d = run(args)
        self.assertEqual(d.returncode, 0)
        j = json.loads(d.stdout)
        self.assertGreater(j["summary"]["unverifiedItems"], 0)
        s = run(args + ["--strict"])
        self.assertEqual(s.returncode, 1, s.stdout[:300])

    def test_clean_with_config_passes_both(self):
        a = ["scripts/sim_sanity.py", "check", "--csv", "examples/wave_clean.csv", "--config", "examples/config_clean.json"]
        self.assertEqual(run(a).returncode, 0)
        self.assertEqual(run(a + ["--strict"]).returncode, 0)

if __name__ == "__main__":
    unittest.main()
