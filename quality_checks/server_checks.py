import unittest
import re
from unittest.mock import patch

from cbg_reader.reader import ListingData
from cbg_reader.server import (
    APP_DIR,
    MAX_PAGE_SIZE,
    _ai_context_payload,
    _bind_error_message,
    _pve_data_payload,
    _page_text_payload,
    _report_payload,
    _rendered_summary_payload,
    _section_payload,
    _server_url,
    _yuhun_items_payload,
    load_index_html,
    main,
)


class IndexHtmlTests(unittest.TestCase):
    def test_serves_built_react_entrypoint(self):
        html = load_index_html()

        self.assertIn('<div id="root"></div>', html)
        self.assertIn('type="module"', html)
        self.assertIn("/assets/", html)

    def test_built_entrypoint_references_existing_assets(self):
        html = load_index_html()
        asset_paths = re.findall(r'["\'](/assets/[^"\']+)["\']', html)

        self.assertGreaterEqual(len(asset_paths), 2)
        for asset_path in asset_paths:
            self.assertTrue((APP_DIR / asset_path.removeprefix("/")).is_file(), asset_path)


class ServerCliTests(unittest.TestCase):
    def test_server_url_uses_host_and_port(self):
        self.assertEqual(_server_url("127.0.0.1", 8010), "http://127.0.0.1:8010")

    def test_main_passes_preview_args_to_serve(self):
        with patch("cbg_reader.server.serve") as serve:
            result = main(["--host", "127.0.0.1", "--port", "8010", "--open"])

        self.assertEqual(result, 0)
        serve.assert_called_once_with("127.0.0.1", 8010, open_browser=True)

    def test_bind_error_message_suggests_next_port(self):
        message = _bind_error_message("127.0.0.1", 8000, OSError("address already in use"))

        self.assertIn("127.0.0.1:8000", message)
        self.assertIn("--port 8001 --open", message)


class ReportPayloadTests(unittest.TestCase):
    def test_report_payload_only_returns_frontend_view_model(self):
        listing = ListingData(
            source_url="https://yys.cbg.163.com/example",
            item_id="order",
            equip_data={"heavy": True},
            role_analysis={"heroes": {"units": [1, 2, 3]}},
            report_view={"overview": {"name": "role"}},
        )

        payload = _report_payload(listing)

        self.assertEqual(payload["report_view"]["overview"]["name"], "role")
        self.assertNotIn("equip_data", payload)
        self.assertNotIn("role_analysis", payload)

    def test_rendered_summary_payload_calls_crawler(self):
        with patch("cbg_reader.server.crawl_rendered_summary") as crawl:
            crawl.return_value = {"schema_version": "rendered-summary:v1", "yzg": {"enabled": True}}

            payload = _rendered_summary_payload({"url": "https://yys.cbg.163.com/cgi/mweb/equip/11/order"})

        self.assertTrue(payload["yzg"]["enabled"])
        crawl.assert_called_once_with("https://yys.cbg.163.com/cgi/mweb/equip/11/order", wait_ms=8000)

    def test_ai_context_payload_contains_machine_readable_summary(self):
        listing = ListingData(
            source_url="https://yys.cbg.163.com/example",
            item_id="order",
            server_id="20",
            report_view={
                "overview": {"name": "role", "listing": {"current_price_text": "¥1,000"}},
                "assets": {"draw_power": {"total": 88}},
                "yuhun": {"default_speed_tiers": {"tiers": [{"total_speed": 180}]}},
                "pve": {"profiles": [{"key": "pve", "label": "PVE", "average_panel": 27000}]},
                "heroes": {"uncollected_ticket_count": 2, "missing_count": 1},
                "frames": {"valuable": [{"id": "frame", "name": "高价值头像框"}]},
                "yinyangshu": {"onmyoji_count": 1},
            },
        )

        payload = _ai_context_payload(listing)

        self.assertEqual(payload["schema_version"], "ai-context-v1")
        self.assertEqual(payload["summary"]["price"], "¥1,000")
        self.assertEqual(payload["summary"]["draw_power"], 88)
        self.assertEqual(payload["summary"]["top_speed"], 180)
        self.assertIn("pve_output_panel", payload["capabilities"])
        self.assertNotIn("page_text_json_matching", payload["capabilities"])

    def test_section_payload_returns_requested_domain(self):
        listing = ListingData(
            source_url="https://yys.cbg.163.com/example",
            role_analysis={"heroes": {"units": [1, 2, 3]}},
        )

        payload = _section_payload(listing, {"section": "heroes"})

        self.assertEqual(payload["data"]["units"], [1, 2, 3])

    def test_page_text_payload_returns_domain_evidence(self):
        listing = ListingData(
            source_url="https://yys.cbg.163.com/example",
            item_id="order",
            server_id="20",
            summary={
                "page_text_context": {
                    "node_count": 1,
                    "matched_node_count": 1,
                    "json_scalar_count": 1,
                    "nodes": [{"source": "listing_data", "path": "listing.highlights[0]", "text": "六星结界卡 3"}],
                    "matches": [
                        {
                            "node_index": 0,
                            "node_text": "六星结界卡 3",
                            "node_path": "listing.highlights[0]",
                            "json_path": "equip_desc.lbscards.200026.num",
                            "json_value": 3,
                            "kind": "contains_number",
                        }
                    ],
                    "domains": {"assets": {"node_count": 1, "match_count": 1}},
                }
            },
        )

        payload = _page_text_payload(listing, {"section": "assets"})

        self.assertEqual(payload["page_text"]["section"], "assets")
        self.assertEqual(payload["page_text"]["matches"][0]["json_path"], "equip_desc.lbscards.200026.num")
        self.assertNotIn("equip_data", payload)

    def test_yuhun_items_payload_filters_and_caps_page_size(self):
        listing = ListingData(
            source_url="https://yys.cbg.163.com/example",
            yuhun_analysis={
                "items": [
                    {"uuid": "wanted", "name": "招财猫", "position": 2},
                    {"uuid": "other-suit", "name": "火灵", "position": 2},
                    {"uuid": "other-position", "name": "招财猫", "position": 4},
                ]
            },
        )

        payload = _yuhun_items_payload(
            listing,
            {"suit": "招财猫", "position": 2, "page_size": MAX_PAGE_SIZE + 100},
        )

        self.assertEqual(payload["page_size"], MAX_PAGE_SIZE)
        self.assertEqual(payload["total"], 1)
        self.assertEqual(payload["items"][0]["uuid"], "wanted")
        self.assertEqual(payload["performance"]["source_item_count"], 3)
        self.assertEqual(payload["performance"]["filtered_item_count"], 1)
        self.assertIn("filter_yuhun_items_ms", payload["performance"])

    def test_pve_data_payload_uses_listing_cache(self):
        listing = ListingData(source_url="https://yys.cbg.163.com/example", yuhun_analysis={"items": []})

        first = _pve_data_payload(listing)
        self.assertFalse(first["performance"]["cache_hit"])
        second = _pve_data_payload(listing)

        self.assertTrue(second["performance"]["cache_hit"])
        self.assertIn("compute_pve_ms", second["performance"])
        self.assertTrue(all(profile["available_build_count"] == 0 for profile in first["profiles"]))


if __name__ == "__main__":
    unittest.main()
