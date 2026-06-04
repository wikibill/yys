import unittest

from cbg_reader.analysis.role import analyze_role


class AnalyzeRoleTests(unittest.TestCase):
    def setUp(self):
        self.config = {
            "hero_info": {
                "ssr_hero": {
                    "101": {"name": "\u7532"},
                    "102": {"name": "\u4e59"},
                }
            },
            "hero_list": [
                [101, "\u7532", 4],
                [102, "\u4e59", 4],
            ],
            "skin_list": {
                "skin-1": "\u76ae\u80a4\u4e00",
                "skin-2": "\u76ae\u80a4\u4e8c",
                "skin-ignored": "\u5ffd\u7565\u76ae\u80a4",
            },
            "skin_blacklist": ["skin-ignored"],
            "collection_skin_data": {"skin-1": {}},
            "cbg_special_skin_list": {"100": "\u9650\u5b9a\u5238"},
            "cbg_special_skin_list_2": {"200": "\u7279\u6b8a\u5238"},
            "head_skin_list": {
                "901130": "\u4eac\u90fd\u4e4b\u4e3b",
                "normal": "\u666e\u901a\u6846",
            },
            "honor_list": {
                "honor-1": {"name": "\u5fbd\u7ae0\u4e00", "desc": "\u63cf\u8ff0"},
                "honor-valuable": {"name": "\u4eac\u90fd\u540d\u58eb\u5fbd\u7ae0", "desc": "\u9ad8\u4ef7\u503c\u5fbd\u7ae0"},
            },
            "qiling_list": {
                "100": {"name": "\u5951\u7075\u4e00", "desc": "\u5951\u7075\u8bf4\u660e"},
                "7": {"name": "\u672f\u5370\u4e00", "desc": "\u672f\u5370\u8bf4\u660e"},
            },
            "yinyangshu_skin": {
                "one": {"name": "\u9634\u9633\u672f\u4e00"},
                "two": {"name": "\u9634\u9633\u672f\u4e8c"},
            },
        }
        self.data = {
            "name": "\u6d4b\u8bd5\u89d2\u8272",
            "lv": 60,
            "origin_server_name": "\u6d4b\u8bd5\u670d",
            "sign_days": 100,
            "heroes": {
                "hero-unit": {
                    "heroId": 101,
                    "name": "\u7532",
                    "rarity": 4,
                    "star": 6,
                    "level": 40,
                    "awake": 1,
                    "skinfo": [[1, 5], [2, 5], [3, 5]],
                },
                "onmyoji-unit": {
                    "heroId": 10,
                    "name": "\u6674\u660e",
                    "level": 60,
                    "skinfo": [[1003, 5], [1009, 5], [1011, 5]],
                    "selectSkills": [1003, 1009, 1011],
                },
            },
            "hero_history": {
                "ssr": {
                    "got": 1,
                    "all": 2,
                    "101": ["\u7532", 1],
                    "102": ["\u4e59", 0],
                }
            },
            "hero_fragment": {
                "fragment-unit": {"hero_id": 102, "num": 50},
            },
            "damo_count_dict": {
                "4": {"411": 2},
                "5": {"411": 3, "410": 1},
            },
            "ticket_items": {
                "one": {"name": "500天未收录", "num": 1},
                "two": {"name": "999天未收录", "count": 2},
                "three": {"name": "SSR/SP未收录", "amount": 3},
            },
            "goyu": 123,
            "gameble_card": 45,
            "money": 678,
            "strength": 90,
            "skin": {
                "ss": [["ignored", "ignored", "skin-1"]],
                "yinyangshu": [["one"]],
            },
            "fengzidu": 88,
            "cbg_special_skin_list": {
                "currency_100": 2,
                "currency_413564": 99,
            },
            "cbg_special_skin_list_2": {
                "currency_200": 2,
            },
            "hunlings": [
                {"id": 100, "mark_gid": 1, "star": 6, "lv": 20, "shiny": 1, "marks": [7]},
                {"mark_gid": 2, "star": 5, "lv": 10, "shiny": 0},
            ],
            "head_skin": {"901130": "\u4eac\u90fd\u4e4b\u4e3b"},
            "head_skin_count": {"901130": 2},
            "honors": ["honor-1", "honor-valuable"],
            "honors_detail": {"honor-1": {"level": 3}, "honor-valuable": {"level": 5}},
        }

    def test_analyzes_public_role_domains(self):
        analysis = analyze_role(self.data, self.config)

        self.assertEqual(analysis["overview"]["name"], "\u6d4b\u8bd5\u89d2\u8272")
        self.assertEqual(analysis["heroes"]["unit_count"], 1)
        self.assertEqual(analysis["heroes"]["full_skill_unit_count"], 1)
        self.assertEqual(analysis["heroes"]["missing_gallery_count"], 1)
        self.assertEqual(analysis["heroes"]["synthesizable_missing_count"], 1)
        self.assertEqual(analysis["heroes"]["missing_gallery"][0]["fragment_count"], 50)
        self.assertEqual(analysis["heroes"]["yuxing_damo_count"], 5)
        self.assertEqual(analysis["heroes"]["uncollected_ticket_count"], 6)
        self.assertEqual(analysis["assets"]["mystery_amulet"], 45)
        self.assertEqual(analysis["hunlings"]["six_star_count"], 1)
        self.assertEqual(analysis["hunlings"]["items"][0]["name"], "\u5951\u7075\u4e00")
        self.assertEqual(analysis["hunlings"]["items"][0]["marks_detail"][0]["name"], "\u672f\u5370\u4e00")
        self.assertEqual(analysis["frames"]["valuable"][0]["name"], "\u4eac\u90fd\u4e4b\u4e3b")
        self.assertEqual(analysis["honors"]["items"][0]["name"], "\u5fbd\u7ae0\u4e00")
        self.assertEqual(analysis["honors"]["valuable_count"], 1)
        self.assertEqual(analysis["honors"]["valuable"][0]["name"], "\u4eac\u90fd\u540d\u58eb\u5fbd\u7ae0")
        self.assertEqual(analysis["yinyangshu"]["onmyoji_count"], 1)
        self.assertEqual(analysis["yinyangshu"]["display_items"][0]["skill_summary"], "3 个技能，等级 5 / 5 / 5")
        self.assertEqual(analysis["yinyangshu"]["theme_owned_count"], 1)
        self.assertEqual(analysis["yinyangshu"]["display_items"][0]["name"], "\u6674\u660e")

    def test_reports_skin_gaps_and_official_card_rules(self):
        skins = analyze_role(self.data, self.config)["skins"]

        self.assertEqual(skins["shikigami_skin"]["official_owned_count"], 1)
        self.assertEqual(skins["shikigami_skin"]["owned_count"], 1)
        self.assertEqual(skins["shikigami_skin"]["missing_count"], 1)
        self.assertFalse(skins["shikigami_skin"]["complete"])
        self.assertEqual(
            skins["special_skin_cards"],
            [
                {
                    "id": "100",
                    "name": "\u9650\u5b9a\u5238",
                    "count": 2,
                    "source": "cbg_special_skin_list",
                },
                {
                    "id": "200",
                    "name": "\u7279\u6b8a\u5238",
                    "count": 1,
                    "source": "cbg_special_skin_list_2",
                },
            ],
        )

    def test_reports_valuable_frames_by_name(self):
        self.config["head_skin_list"]["month-card"] = "\u76f8\u4f34\u6708\u5361\u6846"
        self.data["head_skin"]["frame-sun-moon"] = "\u65e5\u6708\u540c\u8f89"
        self.data["head_skin"]["month-card"] = "\u76f8\u4f34\u6708\u5361\u6846"
        self.data["head_skin_count"]["month-card"] = 6

        frames = analyze_role(self.data, self.config)["frames"]
        valuable = {item["name"]: item for item in frames["valuable"]}

        self.assertEqual(valuable["\u65e5\u6708\u540c\u8f89"]["count"], 1)
        self.assertEqual(valuable["\u76f8\u4f34\u6708\u5361\u6846"]["count"], 6)

    def test_summarizes_skin_categories_using_the_smaller_side(self):
        self.config["yard_skin"] = {
            "yard-1": {"name": "\u5ead\u9662\u4e00"},
            "yard-2": {"name": "\u5ead\u9662\u4e8c"},
            "yard-3": {"name": "\u5ead\u9662\u4e09"},
        }
        self.config["collection_skin_data"] = {
            "skin-1": "\u5178\u85cf\u4e00",
            "premium-1": "\u5178\u85cf\u4e00\u00b7\u81fb\u85cf",
        }
        self.data["skin"]["yard"] = [["yard-1"], ["yard-2"]]
        self.data["skin"]["ss"].append(["ignored", "ignored", "premium-1"])

        skins = analyze_role(self.data, self.config)["skins"]
        categories = {item["key"]: item for item in skins["categories"]}

        self.assertEqual(categories["yard"]["owned_count"], 2)
        self.assertEqual(categories["yard"]["missing_count"], 1)
        self.assertEqual(categories["yard"]["display_mode"], "missing")
        self.assertEqual(categories["yard"]["display_items"], [{"id": "yard-3", "name": "\u5ead\u9662\u4e09"}])
        self.assertEqual(categories["premium_collection"]["owned_count"], 1)
        self.assertTrue(categories["premium_collection"]["complete"])

    def test_complete_gallery_does_not_report_missing_items(self):
        self.data["hero_history"]["ssr"]["got"] = 2

        heroes = analyze_role(self.data, self.config)["heroes"]

        self.assertTrue(heroes["gallery"]["ssr"]["complete"])
        self.assertEqual(heroes["missing_gallery"], [])
        self.assertEqual(heroes["synthesizable_missing"], [])

    def test_only_reports_ur_sp_and_ssr_gallery_gaps(self):
        self.config["hero_info"]["sr_hero"] = {"301": {"name": "\u4e19"}}
        self.config["hero_list"].append([301, "\u4e19", 3])
        self.data["hero_history"]["sr"] = {
            "got": 0,
            "all": 1,
            "301": ["\u4e19", 0],
        }

        heroes = analyze_role(self.data, self.config)["heroes"]

        self.assertNotIn("sr", heroes["gallery"])
        self.assertEqual(heroes["missing_gallery_count"], 1)
        self.assertEqual(heroes["missing_gallery"][0]["rarity"], "SSR")

    def test_yinyangshu_passive_skill_is_marked_and_only_level_is_reported(self):
        self.data["heroes"]["onmyoji-unit"]["skinfo"] = [
            {"id": 1001, "level": 1, "max_level": 5, "type": "passive-skill", "name": "被动一"},
            {"id": 1002, "level": 6, "max_level": 6, "type": "passive-skill", "name": "被动二"},
            {"id": 1003, "level": 5, "max_level": 5, "name": "主动"},
        ]

        yinyangshu = analyze_role(self.data, self.config)["yinyangshu"]

        skills = yinyangshu["display_items"][0]["skills"]

        self.assertNotIn("full_skill_count", yinyangshu)
        self.assertNotIn("not_full_items", yinyangshu)
        self.assertTrue(skills[0]["passive"])
        self.assertEqual(skills[0]["skill_kind"], "passive-skill")
        self.assertNotIn("full", skills[0])
        self.assertNotIn("max_level", skills[0])
        self.assertEqual(yinyangshu["display_items"][0]["skill_summary"], "3 个技能，等级 1 / 6 / 5")

    def test_yinyangshu_level_one_normal_skill_is_only_reported_as_level(self):
        self.data["heroes"]["onmyoji-unit"]["skinfo"] = [
            {"id": 1001, "level": 1, "max_level": 5, "type": "active-skill", "name": "主动一"},
            {"id": 1002, "level": 5, "max_level": 5, "name": "主动二"},
        ]

        yinyangshu = analyze_role(self.data, self.config)["yinyangshu"]

        self.assertNotIn("full_skill_count", yinyangshu)
        self.assertNotIn("not_full_skills", yinyangshu["display_items"][0])
        self.assertEqual(yinyangshu["display_items"][0]["skill_summary"], "2 个技能，等级 1 / 5")


if __name__ == "__main__":
    unittest.main()
