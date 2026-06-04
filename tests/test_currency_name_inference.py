import unittest

from currency_name_inference import (
    collect_asset_dom_items,
    collect_html_li_items,
    collect_html_text_nodes,
    extract_asset_content_items,
    extract_labeled_amounts,
    extract_non_yuhun_numeric_values,
    infer_currency_names,
    infer_rendered_json_labels,
)


class CurrencyNameInferenceTests(unittest.TestCase):
    def test_collects_rendered_html_text_nodes(self):
        nodes = collect_html_text_nodes(
            """
            <main>
              <section><span>御灵境之钥</span><b>5905</b></section>
              <script>window.x = 1</script>
            </main>
            """
        )

        self.assertEqual([node["text"] for node in nodes], ["御灵境之钥", "5905"])

    def test_infers_currency_name_from_unique_rendered_count(self):
        result = infer_currency_names(
            "<section><span>御灵境之钥</span><b>5905</b></section>",
            {"cbg_currency_list": {"currency_900215": 5905}},
        )

        self.assertEqual(result["confirmed_labels"]["currency_900215"]["label"], "御灵境之钥")
        self.assertIn('"currency_900215": "御灵境之钥"', result["python_mapping"])

    def test_infers_currency_name_from_section_ul_li_id(self):
        result = infer_currency_names(
            """
            <section>
              <h3>资产</h3>
              <ul>
                <li id="currency_900120">大蛇的逆鳞 20556</li>
              </ul>
            </section>
            """,
            {"cbg_currency_list": {"currency_900120": 20556}},
        )

        item = result["confirmed_labels"]["currency_900120"]
        self.assertEqual(item["label"], "大蛇的逆鳞")
        self.assertEqual(item["count"], 20556)
        self.assertEqual(item["confidence"], "li_id_and_count")

    def test_li_numeric_id_can_match_currency_key(self):
        result = infer_currency_names(
            "<section><ul><li id=\"900120\">大蛇的逆鳞 20556</li></ul></section>",
            {"cbg_currency_list": {"currency_900120": 20556}},
        )

        self.assertEqual(result["confirmed_labels"]["currency_900120"]["label"], "大蛇的逆鳞")

    def test_li_id_must_pass_count_check_when_count_is_present(self):
        result = infer_currency_names(
            "<section><ul><li id=\"currency_900120\">大蛇的逆鳞 1</li></ul></section>",
            {"cbg_currency_list": {"currency_900120": 20556}},
        )

        self.assertNotIn("currency_900120", result["confirmed_labels"])

    def test_collects_li_items_with_id_and_full_text(self):
        items = collect_html_li_items("<section><ul><li id=\"currency_900120\">大蛇的逆鳞 <b>20556</b></li></ul></section>")

        self.assertEqual(items[0]["id"], "currency_900120")
        self.assertEqual(items[0]["text"], "大蛇的逆鳞 20556")

    def test_marks_ambiguous_count_without_confirming(self):
        result = infer_currency_names(
            "<section><span>道具甲 10</span><span>道具乙 10</span></section>",
            {"cbg_currency_list": {"currency_1": 10}},
        )

        self.assertEqual(result["confirmed_labels"], {})
        self.assertEqual(result["ambiguous_matches"][0]["count"], 10)

    def test_matches_non_yuhun_json_and_excludes_yuhun_inventory(self):
        result = infer_rendered_json_labels(
            "<section><span>御灵境之钥</span><b>5905</b><span>满速御魂</span><b>771</b></section>",
            {
                "cbg_currency_list": {"currency_900215": 5905},
                "inventory": {"uuid": {"level": 771, "pos": 2}},
            },
        )

        self.assertIn("currency_900215", result["confirmed_labels"])
        self.assertNotIn("inventory.uuid.level", result["confirmed_labels"])

    def test_extracts_all_non_yuhun_numeric_values(self):
        values = extract_non_yuhun_numeric_values(
            {
                "goyu": 648,
                "cbg_currency_list": {"currency_900215": "5905"},
                "inventory": {"uuid": {"level": 15}},
            }
        )

        by_key = {item["key"]: item for item in values}
        self.assertEqual(by_key["goyu"]["count"], 648)
        self.assertEqual(by_key["currency_900215"]["count"], 5905)
        self.assertNotIn("inventory.uuid.level", by_key)

    def test_extracts_labeled_amounts_from_adjacent_nodes_and_filters_price(self):
        amounts = extract_labeled_amounts(
            [
                {"text": "御灵境之钥", "path": "span"},
                {"text": "5905", "path": "b"},
                {"text": "商品价格 888", "path": "span"},
            ]
        )

        self.assertEqual(amounts[0]["label"], "御灵境之钥")
        self.assertNotIn("商品价格", {item["label"] for item in amounts})


    def test_repairs_common_gbk_mojibake_from_rendered_dom(self):
        nodes = collect_html_text_nodes("<section><span>鍕剧帀</span><b>648</b></section>")

        self.assertEqual([node["text"] for node in nodes], ["勾玉", "648"])

    def test_extracts_asset_id_from_icon_asset_class(self):
        items = collect_asset_dom_items(
            """
            <section>
              <ul>
                <li>
                  <i class="icon icon-asset-900216"></i>
                  <span class="name">八岐大蛇鳞片</span>
                  <span class="val">7982</span>
                </li>
              </ul>
            </section>
            """
        )

        self.assertEqual(items[0]["key"], "currency_900216")
        self.assertEqual(items[0]["label"], "八岐大蛇鳞片")
        self.assertEqual(items[0]["count"], 7982)

    def test_extracts_asset_content_modules_without_detail_json(self):
        result = extract_asset_content_items(
            {
                "found": True,
                "modules": [
                    {
                        "title": "资产",
                        "html": """
                        <div class="module">
                          <div class="title">资产</div>
                          <section>
                            <ul>
                              <li>
                                <i class="icon icon-asset-900217"></i>
                                <span class="name">大蛇的逆鳞</span>
                                <span class="val">253</span>
                              </li>
                            </ul>
                          </section>
                        </div>
                        """,
                    }
                ],
            }
        )

        self.assertEqual(result["item_count"], 1)
        self.assertEqual(result["items"][0]["key"], "currency_900217")
        self.assertEqual(result["items"][0]["label"], "大蛇的逆鳞")


if __name__ == "__main__":
    unittest.main()
