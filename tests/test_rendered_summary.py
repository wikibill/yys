import json
import tempfile
import unittest
from pathlib import Path

from cbg_reader.rendered_summary import merge_kv_results, public_rendered_summary, save_rendered_summary


class RenderedSummaryTests(unittest.TestCase):
    def test_merge_kv_results_deduplicates_items(self):
        result = merge_kv_results(
            {
                "lists": [
                    {
                        "title": "概览",
                        "className": "kv-list cols-2",
                        "text": "勾玉 648 神秘符咒 38",
                        "items": [
                            {"label": "勾玉", "value": "648", "text": "勾玉 648"},
                            {"label": "神秘符咒", "value": "38", "text": "神秘符咒 38"},
                        ],
                    }
                ]
            },
            {
                "lists": [
                    {
                        "title": "概览",
                        "className": "kv-list cols-2",
                        "text": "勾玉 648 神秘符咒 38",
                        "items": [
                            {"label": "勾玉", "value": "648", "text": "勾玉 648"},
                        ],
                    }
                ]
            },
        )

        self.assertEqual(result["count"], 1)
        self.assertEqual(result["item_count"], 2)
        self.assertEqual([item["label"] for item in result["items"]], ["勾玉", "神秘符咒"])

    def test_save_rendered_summary_writes_utf8_json(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            payload = {
                "source_url": "https://yys.cbg.163.com/cgi/mweb/equip/11/order-11-demo",
                "yzg": {"contents": ["金曜符纸"]},
            }

            saved = save_rendered_summary(payload, Path(temp_dir))

            path = Path(saved["path"])
            self.assertTrue(path.is_file())
            data = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(data["yzg"]["contents"], ["金曜符纸"])
            self.assertIn("order-11-demo", saved["file"])

    def test_public_rendered_summary_hides_dom_fields_and_noise_titles(self):
        payload = {
            "schema_version": "rendered-summary:v1",
            "source_url": "https://yys.cbg.163.com/cgi/mweb/equip/11/order",
            "url": "https://yys.cbg.163.com/cgi/mweb/equip/11/order",
            "title": "阴阳师藏宝阁",
            "captured_at": "2026-06-05T00:00:00+00:00",
            "yzg": {
                "found": True,
                "enabled": True,
                "statusText": "• 曜之阁已开启",
                "contents": ["金曜符纸", "曜夜盈辉"],
                "items": [{"name": "金曜符纸", "image": "https://example.invalid/icon.png", "className": "x"}],
                "sections": [{"html": "<div>hidden</div>"}],
            },
            "kv_lists": {
                "count": 1,
                "item_count": 1,
                "lists": [
                    {
                        "index": 0,
                        "title": "御魂 查看全部 >",
                        "className": "kv-list cols-2",
                        "path": "body>div",
                        "items": [
                            {
                                "label": "勾玉",
                                "value": "648",
                                "className": "kv-item",
                                "path": "body>div>li",
                            }
                        ],
                    }
                ],
                "items": [
                    {
                        "label": "勾玉",
                        "value": "648",
                        "title": "御魂 查看全部 >",
                        "className": "kv-item",
                        "path": "body>div>li",
                    },
                    {"label": "aria-label账号关键纸标", "value": "坏数据"},
                ],
            },
        }

        public = public_rendered_summary(payload)

        self.assertNotIn("source_url", public)
        self.assertNotIn("url", public)
        self.assertEqual(public["yzg"]["contents"], ["金曜符纸", "曜夜盈辉"])
        self.assertEqual(public["yzg"]["items"], [{"name": "金曜符纸"}])
        self.assertEqual(public["kv_lists"]["items"], [{"label": "勾玉", "value": "648"}])
        self.assertEqual(public["kv_lists"]["lists"][0]["items"], [{"label": "勾玉", "value": "648"}])
        self.assertNotIn("path", public["kv_lists"]["items"][0])
        self.assertNotIn("title", public["kv_lists"]["items"][0])


if __name__ == "__main__":
    unittest.main()
