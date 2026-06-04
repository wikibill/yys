import unittest

from cbg_reader.analysis.assets import analyze_assets, text_asset_items


class AnalyzeAssetsTests(unittest.TestCase):
    def test_builds_summary_and_three_level_tree(self):
        assets = analyze_assets(
            {
                "goyu": 12,
                "soul_jade": 34,
                "hunyu": 56,
                "gameble_card": 5,
                "ar_gamble_card": 2,
                "cbg_currency_list": {"currency_490017": 2},
                "lbscards": {
                    "200026": {"num": 3, "star": 6, "name": "斗鱼"},
                    "200001": {"num": 99, "star": 5, "name": "太阴符咒"},
                },
                "gold_buff": {"50_percent": 3},
            }
        )

        totals = {item["key"]: item["count"] for item in assets["totals"]}
        self.assertEqual(totals["goyu"], 12)
        self.assertEqual(totals["soul_jade"], 34)
        self.assertEqual(totals["hunyu"], 56)
        labels = {item["key"]: item["label"] for item in assets["totals"]}
        self.assertEqual(labels["soul_jade"], "\u5fa1\u672d")
        self.assertEqual(labels["hunyu"], "\u9b42\u7389")
        self.assertEqual(totals["gameble_card"], 5)
        self.assertEqual(assets["draw_power"], {"goyu_draws": 0, "mystery_amulet": 5, "ar_amulet": 2, "total": 7})
        self.assertEqual(assets["unknown_currency_count"], 1)
        self.assertEqual(assets["unknown_currencies"], {"currency_490017": 2})
        self.assertIn("currency_490017", {item["key"] for item in assets["items"]})
        self.assertEqual(assets["realm_cards"]["total"], 3)
        self.assertIn("lbscards.six_star_total", {item["key"] for item in assets["items"]})
        self.assertIn("\u8d27\u5e01\u8d44\u4ea7", [item["name"] for item in assets["tree"]])
        self.assertIn("\u52a0\u6210\u65f6\u95f4", [item["name"] for item in assets["tree"]])
        self.assertEqual(
            [category["label"] for category in assets["categories"]],
            [
                "\u8d27\u5e01\u8d44\u4ea7",
                "\u76ae\u80a4\u9053\u5177",
                "\u66dc\u4e4b\u9601",
                "\u516d\u661f\u7ed3\u754c\u5361",
                "\u52a0\u6210\u65f6\u95f4",
                "\u5176\u4f59\u8d44\u4ea7",
            ],
        )

    def test_maps_special_skin_currency_names_from_official_config(self):
        assets = analyze_assets(
            {"cbg_currency_list": {"currency_412197": 2}},
            {"cbg_special_skin_list_2": {"412197": "狮子狂歌(限定)"}},
        )

        categories = {category["key"]: category for category in assets["categories"]}
        self.assertIn("狮子狂歌(限定)", {item["label"] for item in categories["skin_tools"]["items"]})

    def test_extracts_asset_summary_from_listing_text(self):
        items = text_asset_items(["曜之阁开启", "六星结界卡 3", "御魂加成时间 12小时"])

        by_key = {item["key"]: item for item in items}
        self.assertEqual(by_key["listing_text.yaozhige_open"]["value"], "已开启")
        self.assertEqual(by_key["listing_text.six_star_realm_card"]["count"], 3)
        self.assertEqual(by_key["listing_text.yuhun_buff_text"]["value"], "12小时")

    def test_maps_known_currency_ids_from_rendered_asset_dom(self):
        assets = analyze_assets({"cbg_currency_list": {"currency_900217": 253, "currency_900216": 7982}})

        labels = {item["key"]: item["label"] for item in assets["items"]}
        self.assertEqual(labels["currency_900217"], "大蛇的逆鳞")
        self.assertEqual(labels["currency_900216"], "八岐大蛇鳞片")
