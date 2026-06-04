import unittest

from cbg_reader.yuhun import analyze_yuhun, build_speed_client_model, parse_game_config_js
from cbg_reader.analysis.config.pve import PVE_PROFILES
from cbg_reader.analysis.yuhun.damage import pve_data_metrics


class ParseGameConfigTests(unittest.TestCase):
    def test_parses_javascript_assignment(self) -> None:
        config = parse_game_config_js(
            'var CBG_GAME_CONFIG={"yuhun_list":[[300034,"蚌精","bengjing","命中15%","护盾"]]};'
        )
        self.assertEqual(config["yuhun_list"][0][1], "蚌精")


class AnalyzeYuhunTests(unittest.TestCase):
    def test_pve_profiles_are_declared_in_config(self) -> None:
        profiles = {profile["key"]: profile for profile in PVE_PROFILES}

        self.assertIn("susanoo", profiles)
        self.assertIn("hunwang_amaterasu", profiles)
        self.assertEqual(profiles["hunwang_amaterasu"]["output_suits"], ("狂骨", "海月火玉", "隐念"))
        self.assertEqual(profiles["hunwang_amaterasu"]["boss_suits"], ("鬼灵歌伎",))
        self.assertEqual(profiles["hunwang_amaterasu"]["speed_requirement"], 152.0)

    def test_calculates_susanoo_full_crit_output_panel_for_four_plus_two_set(self) -> None:
        inventory = {}
        for position in range(1, 5):
            inventory[f"regular-{position}"] = {
                "name": "\u72c2\u9aa8",
                "level": 15,
                "pos": position,
                "qua": 6,
                "suitid": 300048,
                "attrs": [["\u653b\u51fb", "486.00"], ["\u66b4\u51fb", "16.00%"]],
            }
        for position in (5, 6):
            inventory[f"boss-{position}"] = {
                "name": "\u8352\u9ab7\u9ac5",
                "level": 15,
                "pos": position,
                "qua": 6,
                "suitid": 300052,
                "single_attr": ["\u66b4\u51fb", "8.00%"],
                "attrs": [["\u751f\u547d", "100.00"], ["\u66b4\u51fb", "4.00%"]],
            }
        items = analyze_yuhun(
            {"inventory": inventory},
            suits={
                300048: {"id": 300048, "name": "\u72c2\u9aa8"},
                300052: {"id": 300052, "name": "\u8352\u9ab7\u9ac5"},
            },
        )["items"]

        result = pve_data_metrics(items)
        profile = next(profile for profile in result["profiles"] if profile["key"] == "susanoo")

        self.assertEqual(profile["available_build_count"], 1)
        self.assertEqual(profile["average_panel"], 10081.65)
        self.assertEqual(profile["best_build"]["suit"], "\u72c2\u9aa8")
        self.assertEqual(profile["best_build"]["boss_suit"], "\u8352\u9ab7\u9ac5")
        self.assertEqual(profile["best_build"]["crit_rate"], 100.0)
        self.assertEqual(profile["best_build"]["total_attack"], 6721.1)
        self.assertEqual(profile["best_build"]["panel"], 10081.65)

    def test_hunwang_amaterasu_only_uses_selected_suits_and_requires_152_speed(self) -> None:
        inventory = {}
        for position in range(1, 5):
            inventory[f"regular-{position}"] = {
                "name": "\u72c2\u9aa8",
                "level": 15,
                "pos": position,
                "qua": 6,
                "suitid": 300048,
                "attrs": [["\u653b\u51fb", "486.00"], ["\u66b4\u51fb", "16.00%"], ["\u901f\u5ea6", "6.00"]],
            }
        for position in (5, 6):
            inventory[f"boss-{position}"] = {
                "name": "\u9b3c\u7075\u6b4c\u4f0e",
                "level": 15,
                "pos": position,
                "qua": 6,
                "suitid": 300077,
                "single_attr": ["\u66b4\u51fb", "8.00%"],
                "attrs": [["\u751f\u547d", "100.00"], ["\u66b4\u51fb", "4.00%"], ["\u901f\u5ea6", "5.00"]],
            }
        items = analyze_yuhun(
            {"inventory": inventory},
            suits={
                300048: {"id": 300048, "name": "\u72c2\u9aa8"},
                300077: {"id": 300077, "name": "\u9b3c\u7075\u6b4c\u4f0e"},
            },
        )["items"]

        profile = next(profile for profile in pve_data_metrics(items)["profiles"] if profile["key"] == "hunwang_amaterasu")

        self.assertEqual(profile["output_suits"], ("\u72c2\u9aa8", "\u6d77\u6708\u706b\u7389", "\u9690\u5ff5"))
        self.assertEqual(profile["boss_suits"], ("\u9b3c\u7075\u6b4c\u4f0e",))
        self.assertEqual(profile["build_count"], 3)
        self.assertEqual(profile["available_build_count"], 1)
        self.assertEqual(profile["best_build"]["suit"], "\u72c2\u9aa8")
        self.assertEqual(profile["best_build"]["boss_suit"], "\u9b3c\u7075\u6b4c\u4f0e")
        self.assertEqual(profile["best_build"]["speed"], 153.0)

    def test_pve_metrics_indexes_only_public_level_15_six_star_candidates(self) -> None:
        result = pve_data_metrics(
            [
                {"uuid": "usable", "name": "\u72c2\u9aa8", "position": 1, "is_level_15": True, "stars": 6},
                {"uuid": "unrelated", "name": "\u62db\u8d22\u732b", "position": 1, "is_level_15": True, "stars": 6},
                {"uuid": "low-level", "name": "\u72c2\u9aa8", "position": 2, "is_level_15": False, "stars": 6},
                {"uuid": "low-star", "name": "\u72c2\u9aa8", "position": 3, "is_level_15": True, "stars": 5},
            ]
        )

        profile = next(profile for profile in result["profiles"] if profile["key"] == "susanoo")

        self.assertEqual(result["indexed_item_count"], 2)
        self.assertEqual(profile["candidate_item_count"], 1)

    def test_restores_obfuscated_public_soul_names_and_speed_attributes(self) -> None:
        speed_rolls = [["speedAdditionVal", 0.9] for _ in range(6)]
        result = analyze_yuhun(
            {
                "inventory": {
                    "obfuscated": {
                        "name": "???",
                        "level": 15,
                        "pos": 2,
                        "qua": 6,
                        "suitid": 300002,
                        "attrs": [["??", "57.00"], ["??", "16.20"]],
                        "rattr": speed_rolls,
                    }
                }
            },
            suits={300002: {"id": 300002, "name": "\u62db\u8d22\u732b"}},
        )

        item = result["items"][0]
        self.assertEqual(item["name"], "\u62db\u8d22\u732b")
        self.assertEqual(item["main_attribute"]["name"], "\u901f\u5ea6")
        self.assertEqual(item["sub_attributes"][0]["name"], "\u901f\u5ea6")
        self.assertEqual(item["sub_attributes"][0]["number"], 16.2)
        self.assertEqual(result["landmarks"]["head"]["count"], 1)
        self.assertIn("\u5360\u4f4d\u7b26", result["warnings"][0])

    def test_analyzes_attributes_and_equipped_hero(self) -> None:
        equip_data = {
            "equips_summary": 2,
            "level_15": 1,
            "boss_equips": ["soul-1"],
            "heroes": {
                "hero-uid": {
                    "heroId": 357,
                    "name": "初翎山风",
                    "level": 40,
                    "star": 6,
                    "rarity": 5,
                    "equips": ["soul-1"],
                }
            },
            "inventory": {
                "soul-1": {
                    "itemId": 110006,
                    "name": "胧车",
                    "level": 15,
                    "single_attr": ["防御加成", "16.00%"],
                    "pos": 1,
                    "qua": 6,
                    "suitid": 300051,
                    "attrs": [["攻击", "486.00"], ["速度", "10.26"], ["暴击伤害", "3.91%"]],
                    "rattr": [["speedAdditionVal", 0.8]],
                    "lock": True,
                }
            },
        }
        result = analyze_yuhun(
            equip_data,
            suits={
                300051: {
                    "id": 300051,
                    "name": "胧车",
                    "two_piece_effect": "首领套装",
                    "four_piece_effect": "",
                }
            },
        )
        item = result["items"][0]
        self.assertEqual(result["summary"]["public_detail_count"], 1)
        self.assertEqual(result["summary"]["hidden_by_public_page_count"], 1)
        self.assertTrue(item["is_equipped"])
        self.assertTrue(item["is_boss"])
        self.assertEqual(item["equipped_hero"]["name"], "初翎山风")
        self.assertEqual(item["main_attribute"]["name"], "攻击")
        self.assertEqual(item["sub_attributes"][0]["name"], "速度")
        self.assertEqual(item["attributes_map"]["速度"], 10.26)
        self.assertEqual(item["raw_rolls"][0]["name"], "速度")
        self.assertEqual(item["position_name"], "1号位")


    def test_reports_speed_landmark_and_enhancement_history(self) -> None:
        speed = "\u901f\u5ea6"
        equip_data = {
            "inventory": {
                "head-soul": {
                    "name": "\u6728\u9b45",
                    "level": 15,
                    "pos": 2,
                    "qua": 6,
                    "suitid": 300013,
                    "attrs": [
                        [speed, "57.00"],
                        ["\u751f\u547d", "100.00"],
                        ["\u9632\u5fa1\u52a0\u6210", "2.40%"],
                        ["\u6548\u679c\u547d\u4e2d", "3.90%"],
                        [speed, "16.20"],
                    ],
                    "rattr": [
                        ["maxHpAdditionVal", 0.9],
                        ["defenseAdditionRate", 0.8],
                        ["debuffEnhance", 0.975],
                        ["speedAdditionVal", 0.9],
                        ["speedAdditionVal", 0.8],
                        ["speedAdditionVal", 0.85],
                        ["speedAdditionVal", 0.9],
                        ["speedAdditionVal", 0.95],
                        ["speedAdditionVal", 1.0],
                    ],
                }
                ,
                "unfinished-head-soul": {
                    "name": "\u62db\u8d22\u732b",
                    "level": 12,
                    "pos": 2,
                    "qua": 6,
                    "suitid": 300002,
                    "attrs": [
                        [speed, "46.00"],
                        [speed, "17.00"],
                    ],
                    "rattr": [
                        ["speedAdditionVal", 1.0],
                        ["speedAdditionVal", 1.0],
                        ["speedAdditionVal", 1.0],
                        ["speedAdditionVal", 1.0],
                        ["speedAdditionVal", 1.0],
                        ["speedAdditionVal", 0.6667],
                    ],
                }
                ,
                "second-head-soul": {
                    "name": "\u949f\u7075",
                    "level": 15,
                    "pos": 2,
                    "qua": 6,
                    "suitid": 300004,
                    "attrs": [
                        [speed, "57.00"],
                        [speed, "14.40"],
                    ],
                    "rattr": [
                        ["speedAdditionVal", 0.8],
                        ["speedAdditionVal", 0.8],
                        ["speedAdditionVal", 0.8],
                        ["speedAdditionVal", 0.8],
                        ["speedAdditionVal", 0.8],
                        ["speedAdditionVal", 0.8],
                    ],
                }
            }
        }
        result = analyze_yuhun(equip_data, suits={})
        head = result["landmarks"]["head"]
        item = next(item for item in result["items"] if item["uuid"] == "head-soul")
        events = item["enhancement_history"]["events"]

        self.assertEqual(head["candidate_count"], 2)
        self.assertEqual(head["count"], 2)
        self.assertEqual(head["max_secondary_speed"], 16.2)
        self.assertEqual(head["items"][0]["name"], "\u6728\u9b45")
        self.assertEqual(head["items"][1]["name"], "\u949f\u7075")
        self.assertEqual(result["speed_metrics"]["full_speed_count"], 2)
        self.assertEqual(result["speed_metrics"]["head_count"], 2)
        self.assertEqual(events[3]["phase"], "initial")
        self.assertEqual(events[4]["enhance_level"], 3)
        self.assertEqual(events[-1]["enhance_level"], 15)
        self.assertEqual(events[-1]["attribute_total"], 16.2)

    def test_speed_tiers_remove_previous_lineup_items(self) -> None:
        speed = "\u901f\u5ea6"
        inventory = {}
        for position in range(1, 7):
            for tier, coefficient in ((1, 1.0), (2, 0.8)):
                attrs = (
                    [[speed, "57.00"], [speed, f"{coefficient * 3:.2f}"]]
                    if position == 2
                    else [["\u653b\u51fb", "486.00"], [speed, f"{coefficient * 3:.2f}"]]
                )
                inventory[f"fortune-{tier}-{position}"] = {
                    "name": "\u62db\u8d22\u732b",
                    "level": 15,
                    "pos": position,
                    "qua": 6,
                    "suitid": 300002,
                    "attrs": attrs,
                    "rattr": [["speedAdditionVal", coefficient]],
                }
        result = analyze_yuhun({"inventory": inventory}, suits={})
        scattered = result["speed_tiers"]["scattered"]["tiers"]
        fortune = result["speed_tiers"]["suits"]["\u62db\u8d22\u732b"]["tiers"]

        self.assertEqual([tier["total_speed"] for tier in scattered], [75.0, 71.4])
        self.assertEqual([tier["total_speed"] for tier in fortune], [75.0, 71.4])
        self.assertEqual(scattered[0]["removed_uuids"], [f"fortune-1-{position}" for position in range(1, 7)])
        self.assertEqual(scattered[1]["removed_uuids"], [f"fortune-2-{position}" for position in range(1, 7)])

    def test_speed_client_model_includes_version_for_frontend_cache(self) -> None:
        items = analyze_yuhun(
            {
                "inventory": {
                    "speed-soul": {
                        "name": "\u62db\u8d22\u732b",
                        "level": 15,
                        "pos": 2,
                        "qua": 6,
                        "suitid": 300002,
                        "attrs": [["\u901f\u5ea6", "57.00"], ["\u901f\u5ea6", "16.20"]],
                    }
                }
            },
            suits={300002: {"id": 300002, "name": "\u62db\u8d22\u732b"}},
        )["items"]

        model = build_speed_client_model(items)

        self.assertEqual(model["model_version"], "speed-client-model:v2")
        self.assertEqual(model["suits"], ["\u62db\u8d22\u732b"])
        self.assertEqual(model["items"][0]["uuid"], "speed-soul")
        self.assertEqual(model["items"][0]["main_attribute_name"], "\u901f\u5ea6")


if __name__ == "__main__":
    unittest.main()
