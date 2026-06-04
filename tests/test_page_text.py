import unittest

from cbg_reader.analysis.page_text import build_page_text_context, collect_html_text_nodes, page_text_evidence


class PageTextTests(unittest.TestCase):
    def test_collects_visible_html_text_nodes_with_paths(self):
        nodes = collect_html_text_nodes("<section><h2>资产</h2><p>勾玉 51121</p></section>")

        self.assertEqual([node["text"] for node in nodes], ["资产", "勾玉 51121"])
        self.assertEqual(nodes[1]["path"], "section/p")

    def test_matches_listing_text_nodes_to_json_scalars(self):
        context = build_page_text_context(
            {
                "equip_name": "测试角色",
                "asset_panel": {"currency_hint": "御灵境之钥 5905"},
                "highlights": ["曜之阁开启", "六星结界卡 124", "7头2尾"],
                "platform_type": 2,
                "other_info": {"basic_attrs": ["SSR 156", "六星式神 311", "签到3011天"]},
            },
            {
                "name": "测试角色",
                "area_id": 1,
                "sign_days": 3011,
                "lbscards": {"200026": {"name": "斗鱼", "num": 107, "star": 6}},
                "yzg": 1,
            },
        )

        self.assertGreaterEqual(context["node_count"], 4)
        self.assertIn("测试角色", [node["text"] for node in context["nodes"]])
        self.assertIn("御灵境之钥 5905", [node["text"] for node in context["nodes"]])
        matched_paths = {match["json_path"] for match in context["matches"]}
        self.assertIn("listing.equip_name", matched_paths)
        self.assertIn("equip_desc.sign_days", matched_paths)
        self.assertNotIn("equip_desc.area_id", matched_paths)
        self.assertNotIn("listing.platform_type", matched_paths)
        self.assertIn("heroes", context["domains"])

    def test_page_text_evidence_can_filter_by_domain(self):
        context = build_page_text_context(
            {"highlights": ["六星结界卡 3", "曜之阁开启", "永昼金阶·臻藏"]},
            {"lbscards": {"200026": {"name": "斗鱼", "num": 3, "star": 6}}, "skin": {"ss": [[1, "永昼金阶·臻藏"]]}},
        )

        assets = page_text_evidence(context, "assets")
        skins = page_text_evidence(context, "skins")

        self.assertEqual(assets["section"], "assets")
        self.assertTrue(any("结界卡" in item["node_text"] for item in assets["matches"]))
        self.assertTrue(any("曜之阁" in item["text"] for item in assets["nodes"]))
        self.assertTrue(any("臻藏" in item["node_text"] for item in skins["matches"]))


if __name__ == "__main__":
    unittest.main()
