import ssl
import unittest
from threading import Thread
from time import sleep
from unittest.mock import patch
from urllib.error import HTTPError, URLError

from cbg_reader.reader import (
    CbgReader,
    ListingData,
    ParseError,
    _equip_summary,
    parse_equip_desc_payload,
    parse_listing_html,
    validate_detail_url,
    validate_public_url,
)


class ValidatePublicUrlTests(unittest.TestCase):
    def test_accepts_official_host(self) -> None:
        url = "https://yys.cbg.163.com/cgi/mweb/equip/123456789"
        self.assertEqual(validate_public_url(url), url)

    def test_rejects_other_hosts(self) -> None:
        with self.assertRaises(ParseError):
            validate_public_url("https://example.com/item/123456")

    def test_rejects_credentials(self) -> None:
        with self.assertRaises(ParseError):
            validate_public_url("https://user:pass@yys.cbg.163.com/item/123456")


class ValidateDetailUrlTests(unittest.TestCase):
    def test_accepts_equip_desc_static_url(self) -> None:
        url = (
            "https://cbg-other-desc.res.netease.com/yys/static/equipdesc/"
            "202602070001616-20-XX5KSDYI13IRG.json"
        )
        self.assertEqual(validate_detail_url(url), url)

    def test_rejects_other_hosts(self) -> None:
        with self.assertRaises(ParseError):
            validate_detail_url("https://example.com/yys/static/equipdesc/item.json")

    def test_rejects_other_paths(self) -> None:
        with self.assertRaises(ParseError):
            validate_detail_url("https://cbg-other-desc.res.netease.com/private/item.json")


class ParseEquipDescPayloadTests(unittest.TestCase):
    def test_decodes_nested_json_string(self) -> None:
        version, data = parse_equip_desc_payload(
            {"version": "abc123", "equip_desc": '{"name": "test", "heroes": {}}'}
        )
        self.assertEqual(version, "abc123")
        self.assertEqual(data["name"], "test")

    def test_rejects_missing_equip_desc(self) -> None:
        with self.assertRaises(ParseError):
            parse_equip_desc_payload({"version": "abc123"})


class EquipSummaryTests(unittest.TestCase):
    def test_prefers_official_listing_summary(self) -> None:
        summary = _equip_summary(
            {"name": "raw name", "lv": 60, "heroes": {"a": {}}, "sign_days": 100},
            {
                "equip_name": "official name",
                "equip_level": 60,
                "server_name": "server group",
                "price": 230000,
                "status_desc": "sold",
                "highlights": ["fast"],
                "can_bargain": 1,
                "price_history": [{"price": 250000}, {"price": 230000}],
                "create_time_desc": "2026-06-01 12:00:00",
                "is_publicity": 0,
                "other_info": {
                    "origin_server_name": "origin server",
                    "basic_attrs": ["SSR 150"],
                    "desc_sumup": "SSR 150",
                },
            },
        )
        self.assertEqual(summary["name"], "official name")
        self.assertEqual(summary["basic_attrs"], ["SSR 150"])
        self.assertEqual(summary["raw_heroes_count"], 1)
        self.assertEqual(summary["current_price"], 230000)
        self.assertEqual(summary["current_price_text"], "\u00a52,300.00")
        self.assertTrue(summary["has_bargain"])
        self.assertTrue(summary["has_price_drop"])
        self.assertEqual(summary["listing_time"], "2026-06-01 12:00:00")
        self.assertEqual(summary["publicity_status"], "\u975e\u516c\u793a\u671f")

    def test_extracts_public_listing_bargain_flags(self) -> None:
        summary = _equip_summary(
            {"name": "raw name", "lv": 60},
            {
                "equip_name": "official name",
                "price": 14888800,
                "status": 3,
                "status_desc": "\u88ab\u4e0b\u5355",
                "selling_time": "2026-05-30 21:44:09",
                "selling_time_ago_desc": "3\u5929\u524d",
                "fair_show_end_time": "2026-05-31 21:44:02",
                "pass_fair_show": 1,
                "allow_bargain": True,
                "price_explanation": {
                    "choice_list": [{"price": 14888800, "type": "origin", "label": "\u539f\u4ef7"}],
                },
                "bargain_info": {
                    "bargain_count": 18,
                    "old_price": 14888800,
                    "range_desc": ["119110.39", "148888.00"],
                    "last_accept_price": 0,
                },
            },
        )

        self.assertEqual(summary["current_price_text"], "\u00a5148,888.00")
        self.assertEqual(summary["bargain_count"], 18)
        self.assertEqual(summary["bargain_range"], ["\u00a5119,111", "\u00a5148,887"])
        self.assertEqual(summary["bargain_range_text"], "\u00a5119,111 - \u00a5148,887")
        self.assertFalse(summary["has_price_drop"])
        self.assertEqual(summary["price_choices"][0]["price_text"], "\u00a5148,888.00")

    def test_calculates_bargain_range_from_current_price(self) -> None:
        summary = _equip_summary(
            {"name": "raw name"},
            {
                "equip_name": "official name",
                "price": 1000000,
                "allow_bargain": True,
            },
        )

        self.assertEqual(summary["bargain_range"], ["\u00a58,000", "\u00a59,999"])
        self.assertEqual(summary["bargain_range_text"], "\u00a58,000 - \u00a59,999")

    def test_extracts_price_drop_amount_from_price_explanation(self) -> None:
        summary = _equip_summary(
            {"name": "raw name"},
            {
                "equip_name": "official name",
                "price": 12000000,
                "price_explanation": {
                    "choice_list": [
                        {"price": 15000000, "type": "origin", "label": "\u539f\u4ef7"},
                        {"price": 12000000, "type": "seller_activity", "label": "\u964d\u4ef7"},
                    ],
                    "chose_price": 12000000,
                    "chose_type": "seller_activity",
                },
            },
        )

        self.assertTrue(summary["has_price_drop"])
        self.assertEqual(summary["origin_price_text"], "\u00a5150,000.00")
        self.assertEqual(summary["price_drop_amount_text"], "\u00a530,000.00")


class ParseListingHtmlTests(unittest.TestCase):
    def test_extracts_metadata_and_nested_json(self) -> None:
        html = """
        <html>
          <head>
            <title>page title</title>
            <meta property="og:title" content="test account">
            <meta name="description" content="public listing">
            <script type="application/json">
              {"listing": {"item_id": "99887766", "selling_price": 520, "name": "role"}}
            </script>
          </head>
        </html>
        """
        result = parse_listing_html("https://yys.cbg.163.com/item", html)
        self.assertEqual(result.item_id, "99887766")
        self.assertEqual(result.title, "test account")
        self.assertEqual(result.description, "public listing")
        self.assertEqual(result.price, 520)
        self.assertEqual(result.warnings, [])

    def test_extracts_item_id_from_url(self) -> None:
        result = parse_listing_html(
            "https://yys.cbg.163.com/item?orderid=12345678",
            "<html><head><title>listing</title></head></html>",
        )
        self.assertEqual(result.item_id, "12345678")
        self.assertTrue(result.warnings)

    def test_extracts_realistic_item_id_and_server_id_from_path(self) -> None:
        result = parse_listing_html(
            "https://yys.cbg.163.com/cgi/mweb/equip/20/202602070001616-20-XX5KSDYI13IRG",
            "<html><head><title>listing</title></head></html>",
        )
        self.assertEqual(result.server_id, "20")
        self.assertEqual(result.item_id, "202602070001616-20-XX5KSDYI13IRG")


if __name__ == "__main__":
    unittest.main()
class ListingDataTests(unittest.TestCase):
    def test_compact_dict_omits_heavy_raw_fields_without_mutating_source(self):
        listing = ListingData(
            source_url="https://yys.cbg.163.com/example",
            equip_data={"raw": True},
            yuhun_analysis={"summary": {"count": 1}, "items": [{"uuid": "one"}]},
        )

        compact = listing.to_dict(compact=True)

        self.assertNotIn("equip_data", compact)
        self.assertNotIn("items", compact["yuhun_analysis"])
        self.assertIn("items", listing.yuhun_analysis)

    def test_cache_returns_recent_listing(self):
        reader = CbgReader()
        listing = ListingData(source_url="https://yys.cbg.163.com/example")

        reader._put_cached(listing.source_url, listing)

        self.assertIs(reader._get_cached(listing.source_url), listing)

    def test_concurrent_reads_for_same_listing_are_deduplicated(self):
        class CountingReader(CbgReader):
            calls = 0

            def _read_equip_desc(self, source_url, server_id, item_id):
                self.calls += 1
                sleep(0.03)
                return ListingData(source_url=source_url)

        reader = CountingReader()
        url = "https://yys.cbg.163.com/cgi/mweb/equip/20/order-20-example"
        results = []
        threads = [Thread(target=lambda: results.append(reader.read(url))) for _ in range(2)]

        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()

        self.assertEqual(reader.calls, 1)
        self.assertEqual(len(results), 2)

    def test_quick_read_only_uses_listing_detail(self):
        class QuickReader(CbgReader):
            def _read_equip_detail(self, server_id, item_id, *, include_equip_desc=False):
                self.include_equip_desc = include_equip_desc
                return {
                    "equip_name": "quick role",
                    "equip_level": 60,
                    "price": 10000,
                    "equip_desc_version": "v1",
                    "other_info": {"origin_server_name": "origin server"},
                }

            def _open_with_retry(self, opener, request):
                raise AssertionError("quick read should not fetch equip_desc location")

        reader = QuickReader()
        result = reader.read_quick("https://yys.cbg.163.com/cgi/mweb/equip/20/order-20-example")

        self.assertFalse(reader.include_equip_desc)
        self.assertEqual(result.detail_version, "v1")
        self.assertEqual(result.report_view["overview"]["name"], "quick role")
        self.assertEqual(result.report_view["overview"]["origin_server_name"], "origin server")
        self.assertEqual(result.report_view["overview"]["listing"]["performance"]["partial"], True)

    def test_falls_back_to_embedded_equip_desc_when_static_detail_fails(self):
        class EmbeddedReader(CbgReader):
            detail_calls = []

            def _read_equip_detail(self, server_id, item_id, *, include_equip_desc=False):
                self.detail_calls.append(include_equip_desc)
                if include_equip_desc:
                    return {
                        "equip_name": "embedded listing",
                        "price": 10000,
                        "equip_desc": '{"name": "embedded role", "inventory": {}, "heroes": {}}',
                    }
                return {"equip_name": "base listing", "price": 10000}

            def _open_with_retry(self, opener, request):
                raise HTTPError(
                    request.full_url,
                    307,
                    "redirect",
                    {"Location": "https://cbg-other-desc.res.netease.com/yys/static/equipdesc/order.json"},
                    None,
                )

            def _read_json(self, url):
                raise ParseError("static detail failed")

        reader = EmbeddedReader()
        result = reader._read_equip_desc(
            "https://yys.cbg.163.com/cgi/mweb/equip/17/order",
            "17",
            "order",
        )

        self.assertEqual(reader.detail_calls, [False, True])
        self.assertEqual(result.detail_url, "embedded:get_equip_detail")
        self.assertEqual(result.equip_data["name"], "embedded role")
        self.assertEqual(result.title, "embedded listing")

    def test_open_with_retry_retries_ssl_eof(self):
        class FakeOpener:
            calls = 0

            def open(self, request, timeout):
                self.calls += 1
                if self.calls == 1:
                    raise ssl.SSLError("[SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol")
                return "ok"

        reader = CbgReader()
        with patch("cbg_reader.reader.sleep", lambda _: None):
            result = reader._open_with_retry(FakeOpener(), object())

        self.assertEqual(result, "ok")

    def test_ssl_eof_error_message_is_user_friendly_after_retries(self):
        class FailingReader(CbgReader):
            def _open_with_retry(self, opener, request):
                raise URLError(
                    ssl.SSLError(
                        "[SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol (_ssl.c:1006)"
                    )
                )

        reader = FailingReader()
        with self.assertRaises(ParseError) as context:
            reader._read_equip_detail("20", "order-20-example")

        message = str(context.exception)
        self.assertIn("网络 SSL 连接被对端提前断开", message)
        self.assertNotIn("_ssl.c", message)
