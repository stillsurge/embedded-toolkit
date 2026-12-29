# -*- coding: utf-8 -*-
"""un_mcp.py v1/v2 MCP schema 适配层离线单元测试（不启动 npx、不联网）。

覆盖上游 universal-netlist 2.0.2 实测变更：
- design→schematic、type→prefix、net_name→net、pin_name→pin；
- list_designs→list_schematics、query_xnet_by_net_name→query_xnet_by_net、query_xnet_by_pin_name→query_xnet_by_pin；
- 默认页大小 50 的 next_offset 分页自动拉全并合并 list 与 dict-of-lists；
- v1 服务端参数零改动、不额外分页。
"""
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
import un_mcp as U  # noqa: E402


class FakeClient:
    def __init__(self, tool_names, pages):
        self._tools = [{"name": n} for n in tool_names]
        self.pages = pages  # list of dict payloads in expected call order
        self.calls = []
        self.list_tools_calls = 0

    def list_tools(self):
        self.list_tools_calls += 1
        return self._tools

    def call(self, tool, arguments):
        self.calls.append((tool, dict(arguments)))
        payload = self.pages.pop(0)
        return {"content": [{"type": "text", "text": json.dumps(payload)}]}


class TestUnMcpV2Adapter(unittest.TestCase):
    def test_v2_maps_args_tools_and_paginates_components(self):
        pages = [
            {"components": [{"refdes": ["R1"]}, {"refdes": ["R2"]}], "next_offset": 2},
            {"components": [{"refdes": ["R3"]}], "next_offset": 3},
            {"components": [{"refdes": ["R4"]}]},  # last page: no next_offset
        ]
        fc = FakeClient(["list_schematics", "list_components"], pages)
        dd = U.call_json(fc, "list_components", {"type": "R", "design": "a.kicad_pro"})
        self.assertEqual(len(dd["components"]), 4)
        self.assertNotIn("next_offset", dd)
        # list_tools 只调 1 次（缓存生效），首调 + 2 次分页共 3 次 call
        self.assertEqual(fc.list_tools_calls, 1)
        self.assertEqual(len(fc.calls), 3)
        self.assertEqual(fc.calls[0][0], "list_components")
        self.assertEqual(fc.calls[0][1], {"prefix": "R", "schematic": "a.kicad_pro", "max_results": 100})
        self.assertEqual(fc.calls[1][1]["offset"], 2)
        self.assertEqual(fc.calls[2][1]["offset"], 3)

    def test_v2_renamed_tools_and_arg_keys(self):
        fc = FakeClient(["list_schematics"], [
            {"schematics": [{"name": "x", "design_variants": []}]},
        ])
        dd = U.call_json(fc, "list_designs", {"path": "/tmp"})
        self.assertIn("designs", dd)
        self.assertNotIn("schematics", dd)
        self.assertEqual(fc.calls[0][0], "list_schematics")

        fc2 = FakeClient(["list_schematics"], [{"net": "N1", "nodes": []}])
        U.call_json(fc2, "query_xnet_by_net_name", {"design": "d", "net_name": "N1"})
        self.assertEqual(fc2.calls[0], ("query_xnet_by_net", {"net": "N1", "schematic": "d"}))

        fc3 = FakeClient(["list_schematics"], [{"pin": "U1.1"}])
        U.call_json(fc3, "query_xnet_by_pin_name", {"design": "d", "pin_name": "U1.1"})
        self.assertEqual(fc3.calls[0], ("query_xnet_by_pin", {"pin": "U1.1", "schematic": "d"}))

    def test_v2_paginates_results_and_erc_dicts(self):
        fc = FakeClient(["list_schematics"], [
            {"results": {"s1": [{"refdes": ["R1"]}]}, "next_offset": 1},
            {"results": {"s1": [{"refdes": ["R2"]}]}},
        ])
        dd = U.call_json(fc, "search_components_by_refdes", {"design": "d", "pattern": "^R"})
        self.assertEqual([g["refdes"][0] for g in dd["results"]["s1"]], ["R1", "R2"])

        fc2 = FakeClient(["list_schematics"], [
            {"errors": {"net.single_pin": {"N1": ["U1.1"]}}, "warnings": {}, "next_offset": 1},
            {"errors": {"net.single_pin": {"N2": ["U2.1"]}}, "warnings": {"w": ["x"]}},
        ])
        erc = U.call_json(fc2, "run_erc", {"design": "d"})
        self.assertEqual(set(erc["errors"]["net.single_pin"].keys()), {"N1", "N2"})
        self.assertEqual(erc["warnings"]["w"], ["x"])

    def test_v2_repeated_offset_stops_without_infinite_loop(self):
        fc = FakeClient(["list_schematics"], [
            {"nets": ["/A"], "next_offset": 1},
            {"nets": ["/B"], "next_offset": 1},  # 异常重复 offset：必须终止
        ])
        dd = U.call_json(fc, "list_nets", {"design": "d"})
        self.assertEqual(dd["nets"], ["/A", "/B"])
        self.assertEqual(len(fc.calls), 2)

    def test_v1_client_passes_args_unchanged(self):
        fc = FakeClient(["list_components", "list_designs"], [
            {"components": [{"refdes": ["C1"]}]},
        ])
        dd = U.call_json(fc, "list_components", {"type": "C", "design": "d", "max_results": 50})
        self.assertEqual(len(dd["components"]), 1)
        self.assertEqual(fc.calls, [("list_components", {"type": "C", "design": "d", "max_results": 50})])

    def test_design_error_still_raised_and_discover_prefixes_parses_v2_message(self):
        err_payload = {"error": "No components with prefix '*' found in design 'CM5'. Available prefixes: [C, R, U]"}
        fc = FakeClient(["list_schematics"], [err_payload])
        with self.assertRaises(U.DesignError):
            U.call_json(fc, "list_components", {"type": "*", "design": "d"})

        fc2 = FakeClient(["list_schematics"], [dict(err_payload)])
        prefixes = U.discover_prefixes(fc2, "d")
        self.assertEqual(prefixes, ["C", "R", "U"])


if __name__ == "__main__":
    unittest.main()
