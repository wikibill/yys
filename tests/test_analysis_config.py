import unittest

from cbg_reader.analysis.config.assets import ASSET_SPECS
from cbg_reader.analysis.config.frames import SPECIAL_FRAME_COUNT_RULES, VALUABLE_FRAME_NAMES, VALUABLE_FRAME_SPECS
from cbg_reader.analysis.config.heroes import GALLERY_RARITIES, UNCOLLECTED_TICKET_PATTERNS
from cbg_reader.analysis.config.honors import VALUABLE_HONOR_NAME_PATTERNS
from cbg_reader.analysis.config.yinyangshu import ONMYOJI_HERO_IDS, YINYANGSHU_SKIN_OWNED_ALIASES
from cbg_reader.analysis.config.pve import BOSS_SUITS, OUTPUT_SUITS, PVE_PROFILES, TWO_PIECE_BONUSES
from cbg_reader.analysis.config.skins import COLLECTION_CATEGORY_SPECS, PREMIUM_COLLECTION_MARKERS, SKIN_CATEGORY_SPECS


class AnalysisConfigTests(unittest.TestCase):
    def test_asset_business_order_keeps_important_items_first(self):
        order_by_key = {key: order for key, _label, _path, _summary, order in ASSET_SPECS}

        self.assertLess(order_by_key["goyu"], order_by_key["hunyu"])
        self.assertLess(order_by_key["hunyu"], order_by_key["gameble_card"])
        self.assertLess(order_by_key["gameble_card"], order_by_key["money"])
        self.assertLess(order_by_key["strength"], order_by_key["soul_jade"])

    def test_high_rarity_gallery_and_uncollected_tickets_are_configured(self):
        self.assertEqual(GALLERY_RARITIES, ("ur", "sp", "ssr"))
        labels = {label for label, _needles in UNCOLLECTED_TICKET_PATTERNS}
        self.assertEqual(labels, {"500天未收录", "999天未收录", "SSR/SP未收录"})

    def test_skin_categories_include_official_summary_groups(self):
        labels = {label for _key, label, _config_key, _aliases in SKIN_CATEGORY_SPECS}
        collection_labels = {label for _key, label, _kind in COLLECTION_CATEGORY_SPECS}

        self.assertIn("庭院皮肤", labels)
        self.assertIn("召唤屋皮肤", labels)
        self.assertEqual(collection_labels, {"典藏皮肤", "臻藏皮肤"})
        self.assertIn("臻藏", PREMIUM_COLLECTION_MARKERS)

    def test_pve_profiles_only_reference_configured_suits(self):
        all_suits = set(OUTPUT_SUITS) | set(BOSS_SUITS)

        self.assertTrue(set(OUTPUT_SUITS).issubset(TWO_PIECE_BONUSES))
        for profile in PVE_PROFILES:
            self.assertTrue(set(profile["output_suits"]).issubset(all_suits))
            self.assertTrue(set(profile["boss_suits"]).issubset(all_suits))

    def test_valuable_frames_are_configured(self):
        valuable_ids = {frame_id for frame_id, _name in VALUABLE_FRAME_SPECS}

        self.assertIn("901130", valuable_ids)
        self.assertTrue(all(frame_id and name for frame_id, name in VALUABLE_FRAME_SPECS))
        self.assertIn("鲤跃金松", VALUABLE_FRAME_NAMES)
        self.assertIn("相依月卡框", VALUABLE_FRAME_NAMES)
        self.assertIn("相伴月卡框", VALUABLE_FRAME_NAMES)
        self.assertIn("屡变星霜·长相伴", VALUABLE_FRAME_NAMES)
        self.assertTrue(all(rule["source_id"] in valuable_ids for rule in SPECIAL_FRAME_COUNT_RULES))

    def test_valuable_honor_patterns_are_configured(self):
        self.assertIn("京都名士", VALUABLE_HONOR_NAME_PATTERNS)
        self.assertTrue(all(pattern for pattern in VALUABLE_HONOR_NAME_PATTERNS))

    def test_yinyangshu_sources_are_configured(self):
        self.assertEqual(ONMYOJI_HERO_IDS[10], "\u6674\u660e")
        self.assertIn("yinyangshu", YINYANGSHU_SKIN_OWNED_ALIASES)


if __name__ == "__main__":
    unittest.main()
