import unittest

from cbg_reader.analysis.presenter import present_report


class PresentReportTests(unittest.TestCase):
    def test_presents_all_missing_high_rarity_heroes_without_preview_truncation(self):
        missing = [
            {
                "hero_id": index,
                "name": f"hero-{index}",
                "rarity": "SSR",
                "fragment_count": index,
                "can_synthesize": False,
            }
            for index in range(13)
        ]

        report = present_report(
            {},
            {"heroes": {"missing_gallery": missing, "missing_gallery_count": len(missing)}},
            {},
        )

        self.assertEqual(report["heroes"]["missing_count"], 13)
        self.assertEqual(report["heroes"]["missing_items"], missing)

    def test_presents_assets_as_a_flat_list_without_buffs_or_empty_extras(self):
        report = present_report(
            {},
            {
                "assets": {
                    "items": [
                        {"key": "goyu", "label": "勾玉", "count": 12, "is_summary": True, "source": "field"},
                        {"key": "redheart", "label": "友情点", "count": 0, "is_summary": False, "source": "field"},
                        {"key": "currency_1", "label": "currency_1", "count": 3, "is_summary": False, "source": "dynamic_currency"},
                        {"key": "gold_buff.1", "label": "金币加成", "count": 1, "is_summary": False, "source": "buff"},
                    ]
                }
            },
            {},
        )

        self.assertEqual(report["assets"]["items"], [{"key": "goyu", "label": "勾玉", "count": 12}])

    def test_presents_assets_in_business_priority_order_with_draw_power(self):
        report = present_report(
            {},
            {
                "assets": {
                    "draw_power": {"goyu_draws": 2, "mystery_amulet": 3, "ar_amulet": 4, "total": 9},
                    "items": [
                        {"key": "soul_jade", "label": "御札", "count": 5, "is_summary": True, "source": "field", "order": 80},
                        {"key": "goyu", "label": "勾玉", "count": 200, "is_summary": True, "source": "field", "order": 10},
                        {"key": "hunyu", "label": "魂玉", "count": 1, "is_summary": True, "source": "field", "order": 20},
                        {"key": "gameble_card", "label": "神秘符咒", "count": 3, "is_summary": True, "source": "field", "order": 30},
                    ],
                }
            },
            {},
        )

        self.assertEqual([item["key"] for item in report["assets"]["items"]], ["goyu", "hunyu", "gameble_card", "soul_jade"])
        self.assertEqual(report["assets"]["draw_power"]["total"], 9)

    def test_presents_asset_categories_with_listing_text_summary(self):
        report = present_report(
            {"highlights": ["曜之阁开启"], "basic_attrs": ["六星结界卡 2"]},
            {
                "assets": {
                    "categories": [
                        {
                            "key": "yaozhige",
                            "label": "曜之阁",
                            "items": [],
                        },
                        {
                            "key": "realm_cards",
                            "label": "六星结界卡",
                            "items": [],
                        },
                    ]
                }
            },
            {},
        )

        categories = {category["key"]: category for category in report["assets"]["categories"]}
        self.assertEqual(categories["yaozhige"]["items"][0]["value"], "已开启")
        self.assertEqual(categories["realm_cards"]["items"][0]["count"], 2)

    def test_hides_fallback_misc_asset_labels_from_frontend_view(self):
        report = present_report(
            {},
            {
                "assets": {
                    "categories": [
                        {
                            "key": "misc_assets",
                            "label": "其余资产",
                            "items": [
                                {"key": "currency_490017", "label": "其余资产 490017", "count": 2},
                                {"key": "currency_490018", "label": "其余资产_490018", "count": 3},
                                {"key": "currency_900217", "label": "大蛇的逆鳞", "count": 253},
                            ],
                        }
                    ]
                }
            },
            {},
        )

        items = report["assets"]["categories"][0]["items"]
        self.assertEqual(items, [{"key": "currency_900217", "label": "大蛇的逆鳞", "count": 253, "value": 253, "source": None}])

    def test_preserves_performance_metrics_for_overview(self):
        performance = {"total_ms": 123.4, "analyze_yuhun_ms": 12.3, "cache_hit": False}

        report = present_report({"performance": performance}, {}, {})

        self.assertEqual(report["overview"]["listing"]["performance"], performance)

    def test_presents_hunling_items_for_card_view(self):
        hunlings = {
            "count": 1,
            "six_star_count": 1,
            "level_20_count": 1,
            "shiny_count": 0,
            "by_onmyoji": {"晴明": 1},
            "items": [{"uid": "one", "name": "镇墓兽", "marks_detail": [{"id": 1, "name": "术印"}]}],
        }

        report = present_report({}, {"hunlings": hunlings}, {})

        self.assertEqual(report["hunlings"]["items"], hunlings["items"])

    def test_presents_yinyangshu_progression(self):
        yinyangshu = {
            "available": True,
            "owned_count": 1,
            "onmyoji_count": 1,
            "max_level_count": 1,
            "complete": False,
            "catalog_available": True,
            "detailed_progression_available": True,
            "display_mode": "progression",
            "display_items": [{"uid": "one", "name": "晴明", "level": 60, "skill_summary": "2 个技能，等级 2 / 3"}],
            "remaining_count": 0,
            "items": [{"uid": "one", "name": "晴明"}],
            "theme_owned_count": 2,
        }

        report = present_report({}, {"yinyangshu": yinyangshu}, {})

        self.assertNotIn("not_full_items", report["yinyangshu"])
        self.assertNotIn("full_skill_count", report["yinyangshu"])
        self.assertNotIn("average_skill_level", report["yinyangshu"])
        self.assertEqual(report["yinyangshu"]["display_items"], yinyangshu["display_items"])

    def test_presents_pve_and_speed_model_in_report_view(self):
        report = present_report(
            {},
            {},
            {
                "summary": {"public_detail_count": 0},
                "speed_metrics": {"full_speed_count": 0},
                "landmarks": {},
                "speed_tiers": {"scattered": {"tiers": []}},
                "items": [],
                "pve_data": {"profiles": []},
                "speed_model": {"model_version": "speed-client-model:v2", "items": [], "suits": []},
            },
        )

        self.assertEqual(report["pve"]["profiles"], [])
        self.assertEqual(report["speed_model"]["model_version"], "speed-client-model:v2")

    def test_presents_full_speed_items_grouped_by_numeric_position(self):
        report = present_report(
            {},
            {},
            {
                "summary": {"public_detail_count": 1},
                "speed_metrics": {"full_speed_count": 1},
                "landmarks": {"head": {"count": 1, "items": [{"uuid": "head-item"}]}},
                "speed_tiers": {"scattered": {"tiers": []}},
                "items": [
                    {
                        "uuid": "plain-item",
                        "name": "火灵",
                        "position_name": "2号位",
                        "is_level_15": True,
                        "sub_attributes": [{"name": "速度", "number": 17.4}],
                        "raw_rolls": [{"code": "speedAdditionVal"} for _ in range(6)],
                    },
                    {
                        "uuid": "head-item",
                        "name": "招财猫",
                        "position_name": "2号位",
                        "is_level_15": True,
                        "sub_attributes": [{"name": "速度", "number": 16.2}],
                        "raw_rolls": [{"code": "speedAdditionVal"} for _ in range(6)],
                    },
                ],
            },
        )

        yuhun = report["yuhun"]
        self.assertEqual(yuhun["full_speed_count"], 1)
        self.assertEqual([item["position"] for item in yuhun["full_speed_summary"]], [f"{index}号位" for index in range(1, 7)])
        self.assertEqual(yuhun["full_speed_summary"][1]["items"][0]["name"], "招财猫")
        self.assertEqual(yuhun["landmark_counts"]["head"], 1)
        self.assertEqual(yuhun["full_speed_summary"][1]["items"][0]["landmark_label"], "头")
        self.assertEqual(yuhun["full_speed_summary"][1]["items"][1]["name"], "火灵")

    def test_presents_yuhun_score_summary(self):
        report = present_report(
            {},
            {},
            {
                "summary": {"public_detail_count": 1},
                "speed_metrics": {"full_speed_count": 0},
                "landmarks": {},
                "speed_tiers": {"scattered": {"tiers": []}},
                "items": [
                    {
                        "uuid": "damage-item",
                        "name": "破势",
                        "position_name": "6号位",
                        "level": 15,
                        "stars": 6,
                        "is_level_15": True,
                        "main_attribute": {"name": "暴击伤害"},
                        "attributes_map": {"暴击伤害": 89, "暴击": 12, "攻击加成": 20, "速度": 10},
                    },
                    {
                        "uuid": "low-star",
                        "name": "招财猫",
                        "position_name": "2号位",
                        "level": 15,
                        "stars": 5,
                        "is_level_15": True,
                        "attributes_map": {"速度": 18},
                    },
                ],
            },
        )

        score = report["yuhun"]["score_summary"]
        damage = next(item for item in score["categories"] if item["key"] == "damage")

        self.assertEqual(score["candidate_count"], 1)
        self.assertGreater(damage["best_score"], 0)
        self.assertEqual(damage["display_items"][0]["uuid"], "damage-item")
        self.assertEqual(damage["display_items"][0]["main_attribute_name"], "暴击伤害")
