from __future__ import annotations

import json
import re
import ssl
from dataclasses import dataclass, field
from decimal import Decimal, ROUND_CEILING
from html.parser import HTMLParser
from threading import Lock, RLock
from time import monotonic, perf_counter, sleep
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, urlencode, urlparse
from urllib.request import HTTPRedirectHandler, Request, build_opener

from .analysis import analyze_role
from .analysis.common import as_int
from .analysis.page_text import build_page_text_context, collect_html_text_nodes
from .analysis.presenter import present_report
from .yuhun import analyze_yuhun, build_speed_client_model

ALLOWED_HOST = "yys.cbg.163.com"
ALLOWED_DETAIL_HOST = "cbg-other-desc.res.netease.com"
DETAIL_PATH_PREFIX = "/yys/static/equipdesc/"
MAX_DETAIL_BYTES = 64 * 1024 * 1024
MAX_LISTING_BYTES = 1024 * 1024
CACHE_TTL_SECONDS = 300
CACHE_MAX_ENTRIES = 4
NETWORK_RETRY_ATTEMPTS = 3
NETWORK_RETRY_DELAYS = (0.25, 0.75)
ITEM_ID_KEYS = ("item_id", "orderid", "order_id", "id", "serverid")
PRICE_KEYS = ("price", "selling_price", "sell_price", "amount")
TITLE_KEYS = ("title", "name", "equip_name", "item_name")
DESCRIPTION_KEYS = ("description", "desc", "summary")


class ParseError(ValueError):
    """Raised when a public listing cannot be fetched or parsed."""


@dataclass
class ListingData:
    source_url: str
    item_id: str | None = None
    server_id: str | None = None
    detail_url: str | None = None
    detail_version: str | None = None
    summary: dict[str, Any] = field(default_factory=dict)
    listing_data: dict[str, Any] = field(default_factory=dict)
    equip_data: Any = None
    role_analysis: dict[str, Any] = field(default_factory=dict)
    yuhun_analysis: dict[str, Any] = field(default_factory=dict)
    report_view: dict[str, Any] = field(default_factory=dict)
    title: str | None = None
    description: str | None = None
    price: str | int | float | None = None
    metadata: dict[str, str] = field(default_factory=dict)
    structured_data: list[Any] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    analysis_lock: Lock = field(default_factory=Lock, repr=False)

    def to_dict(self, compact: bool = False) -> dict[str, Any]:
        result = dict(vars(self))
        result.pop("analysis_lock", None)
        if compact:
            result.pop("equip_data", None)
            result["yuhun_analysis"] = {
                key: value
                for key, value in self.yuhun_analysis.items()
                if key not in {"items", "pve_data", "speed_model"}
            }
        return result


class _ListingHtmlParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.metadata: dict[str, str] = {}
        self.title_parts: list[str] = []
        self.json_scripts: list[str] = []
        self._in_title = False
        self._json_script_parts: list[str] | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attributes = {key.lower(): value or "" for key, value in attrs}
        if tag.lower() == "title":
            self._in_title = True
        elif tag.lower() == "meta":
            key = attributes.get("property") or attributes.get("name")
            content = attributes.get("content")
            if key and content:
                self.metadata[key.lower()] = content.strip()
        elif tag.lower() == "script":
            script_type = attributes.get("type", "").lower()
            script_id = attributes.get("id", "").lower()
            if script_type in {"application/json", "application/ld+json"} or script_id in {
                "__next_data__",
                "__nuxt_data__",
            }:
                self._json_script_parts = []

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() == "title":
            self._in_title = False
        elif tag.lower() == "script" and self._json_script_parts is not None:
            text = "".join(self._json_script_parts).strip()
            if text:
                self.json_scripts.append(text)
            self._json_script_parts = None

    def handle_data(self, data: str) -> None:
        if self._in_title:
            self.title_parts.append(data)
        if self._json_script_parts is not None:
            self._json_script_parts.append(data)

    @property
    def title(self) -> str | None:
        title = "".join(self.title_parts).strip()
        return title or None


class _ValidatedPublicRedirectHandler(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        validate_public_url(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


class _ValidatedDetailRedirectHandler(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        validate_detail_url(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


class _NoRedirectHandler(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def validate_public_url(url: str) -> str:
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"}:
        raise ParseError("\u94fe\u63a5\u5fc5\u987b\u4f7f\u7528 http \u6216 https")
    if parsed.username or parsed.password:
        raise ParseError("\u94fe\u63a5\u4e0d\u80fd\u5305\u542b\u767b\u5f55\u51ed\u636e")
    if (parsed.hostname or "").lower() != ALLOWED_HOST:
        raise ParseError(f"\u53ea\u5141\u8bb8\u8bfb\u53d6 {ALLOWED_HOST} \u7684\u516c\u5f00\u9875\u9762")
    return url


def validate_detail_url(url: str) -> str:
    parsed = urlparse(url)
    if parsed.scheme != "https":
        raise ParseError("\u8be6\u60c5\u6570\u636e\u94fe\u63a5\u5fc5\u987b\u4f7f\u7528 https")
    if parsed.username or parsed.password:
        raise ParseError("\u8be6\u60c5\u6570\u636e\u94fe\u63a5\u4e0d\u80fd\u5305\u542b\u767b\u5f55\u51ed\u636e")
    if (parsed.hostname or "").lower() != ALLOWED_DETAIL_HOST:
        raise ParseError("\u8be6\u60c5\u6570\u636e\u94fe\u63a5\u8df3\u8f6c\u5230\u4e86\u672a\u6388\u6743\u57df\u540d")
    if not parsed.path.startswith(DETAIL_PATH_PREFIX):
        raise ParseError("\u8be6\u60c5\u6570\u636e\u94fe\u63a5\u8def\u5f84\u4e0d\u5408\u6cd5")
    return url


def parse_equip_desc_payload(payload: Any) -> tuple[str | None, Any]:
    if not isinstance(payload, dict):
        raise ParseError("\u8be6\u60c5\u6570\u636e\u683c\u5f0f\u4e0d\u5408\u6cd5")
    equip_desc = payload.get("equip_desc")
    if not isinstance(equip_desc, str):
        raise ParseError("\u8be6\u60c5\u6570\u636e\u7f3a\u5c11 equip_desc \u5b57\u6bb5")
    try:
        equip_data = json.loads(equip_desc)
    except json.JSONDecodeError as exc:
        raise ParseError("equip_desc \u4e0d\u662f\u5408\u6cd5 JSON") from exc
    return _string_or_none(payload.get("version")), equip_data


def parse_listing_html(url: str, html: str) -> ListingData:
    parser = _ListingHtmlParser()
    parser.feed(html)
    html_text_nodes = collect_html_text_nodes(html)
    structured_data: list[Any] = []
    for script in parser.json_scripts:
        try:
            structured_data.append(json.loads(script))
        except json.JSONDecodeError:
            continue

    metadata = parser.metadata
    url_server_id, url_item_id = _listing_identity_from_url(url)
    item_id = url_item_id or _find_first(structured_data, ITEM_ID_KEYS)
    title = metadata.get("og:title") or metadata.get("twitter:title") or parser.title
    title = title or _string_or_none(_find_first(structured_data, TITLE_KEYS))
    description = metadata.get("og:description") or metadata.get("description")
    description = description or _string_or_none(_find_first(structured_data, DESCRIPTION_KEYS))
    price = _scalar_or_none(_find_first(structured_data, PRICE_KEYS))

    result = ListingData(
        source_url=url,
        item_id=_string_or_none(item_id),
        server_id=url_server_id,
        title=title,
        description=description,
        price=price,
        metadata=metadata,
        structured_data=structured_data,
        summary={"page_text_context": {"nodes": html_text_nodes, "node_count": len(html_text_nodes), "matches": []}},
    )
    if not result.structured_data:
        result.warnings.append(
            "\u9875\u9762\u4e2d\u672a\u53d1\u73b0\u7ed3\u6784\u5316 JSON\uff0c"
            "\u53ef\u80fd\u9700\u8981\u9488\u5bf9\u5b9e\u9645\u5546\u54c1\u9875\u9762\u8865\u5145\u89e3\u6790\u89c4\u5219"
        )
    if not result.item_id:
        result.warnings.append("\u672a\u8bc6\u522b\u5230\u5546\u54c1\u7f16\u53f7")
    return result


class CbgReader:
    def __init__(self, timeout: float = 10.0) -> None:
        self.timeout = timeout
        self._public_opener = build_opener(_ValidatedPublicRedirectHandler())
        self._detail_opener = build_opener(_ValidatedDetailRedirectHandler())
        self._no_redirect_opener = build_opener(_NoRedirectHandler())
        self._cache: dict[str, tuple[float, ListingData]] = {}
        self._cache_lock = RLock()
        self._listing_locks: dict[str, Lock] = {}

    def read(self, url: str) -> ListingData:
        validate_public_url(url)
        server_id, item_id = _listing_identity_from_url(url)
        if server_id and item_id:
            with self._get_listing_lock(url):
                cached = self._get_cached(url)
                if cached is not None:
                    return cached
                result = self._read_equip_desc(url, server_id, item_id)
                self._put_cached(url, result)
                return result
        return self._read_listing_html(url)

    def read_quick(self, url: str) -> ListingData:
        validate_public_url(url)
        server_id, item_id = _listing_identity_from_url(url)
        if not (server_id and item_id):
            return self._read_listing_html(url)
        total_start = perf_counter()
        listing_start = perf_counter()
        listing_data = self._read_equip_detail(server_id, item_id, include_equip_desc=False)
        summary = _equip_summary({}, listing_data)
        summary["performance"] = {
            "cache_hit": False,
            "fetch_listing_ms": _elapsed_ms(listing_start),
            "total_ms": _elapsed_ms(total_start),
            "partial": True,
        }
        report_view = present_report(summary, {}, _empty_yuhun_analysis())
        return ListingData(
            source_url=url,
            item_id=item_id,
            server_id=server_id,
            detail_version=_string_or_none(listing_data.get("equip_desc_version")),
            summary=summary,
            listing_data=listing_data,
            report_view=report_view,
            title=_string_or_none(listing_data.get("equip_name")),
            price=_scalar_or_none(listing_data.get("price")),
        )

    def _get_listing_lock(self, url: str) -> Lock:
        with self._cache_lock:
            if len(self._listing_locks) >= CACHE_MAX_ENTRIES * 2:
                removable_urls = [
                    key
                    for key, lock in self._listing_locks.items()
                    if key not in self._cache and not lock.locked()
                ]
                for key in removable_urls:
                    del self._listing_locks[key]
            return self._listing_locks.setdefault(url, Lock())

    def _get_cached(self, url: str) -> ListingData | None:
        with self._cache_lock:
            cached = self._cache.get(url)
            if cached is None:
                return None
            cached_at, result = cached
            age = monotonic() - cached_at
            if age <= CACHE_TTL_SECONDS:
                performance = result.summary.get("performance")
                if isinstance(performance, dict):
                    performance["cache_hit"] = True
                    performance["cache_age_ms"] = round(age * 1000, 2)
                return result
            del self._cache[url]
        return None

    def _put_cached(self, url: str, result: ListingData) -> None:
        with self._cache_lock:
            if len(self._cache) >= CACHE_MAX_ENTRIES:
                oldest_url = min(self._cache, key=lambda key: self._cache[key][0])
                del self._cache[oldest_url]
            self._cache[url] = (monotonic(), result)

    def _read_equip_desc(self, source_url: str, server_id: str, item_id: str) -> ListingData:
        total_start = perf_counter()
        performance: dict[str, Any] = {"cache_hit": False}
        listing_start = perf_counter()
        listing_data = self._read_equip_detail(server_id, item_id, include_equip_desc=False)
        performance["fetch_listing_ms"] = _elapsed_ms(listing_start)
        query = urlencode(
            {
                "serverid": server_id,
                "ordersn": item_id,
                "h5_device": "android",
                "app_client": "other",
            }
        )
        endpoint = f"https://{ALLOWED_HOST}/cgi/api/get_equip_desc?{query}"
        request = Request(endpoint, headers=self._headers("application/json"))
        detail_url = None
        version = None
        equip_data = None
        location_start = perf_counter()
        try:
            self._open_with_retry(self._no_redirect_opener, request)
        except HTTPError as exc:
            if exc.code not in {301, 302, 303, 307, 308}:
                raise ParseError(f"\u8be6\u60c5\u63a5\u53e3\u8fd4\u56de HTTP {exc.code}") from exc
            detail_url = exc.headers.get("Location")
        except URLError as exc:
            raise ParseError(f"\u65e0\u6cd5\u8bfb\u53d6\u8be6\u60c5\u63a5\u53e3\uff1a{exc.reason}") from exc
        else:
            raise ParseError("\u8be6\u60c5\u63a5\u53e3\u672a\u8fd4\u56de Location \u8df3\u8f6c\u5730\u5740")
        performance["fetch_detail_location_ms"] = _elapsed_ms(location_start)

        if not detail_url:
            raise ParseError("\u8be6\u60c5\u63a5\u53e3\u7f3a\u5c11 Location \u8df3\u8f6c\u5730\u5740")
        detail_start = perf_counter()
        try:
            detail_url = validate_detail_url(detail_url)
            version, equip_data = parse_equip_desc_payload(self._read_json(detail_url))
        except ParseError as exc:
            fallback_start = perf_counter()
            listing_data = self._read_equip_detail(server_id, item_id, include_equip_desc=True)
            version, equip_data = parse_equip_desc_payload(listing_data)
            detail_url = "embedded:get_equip_detail"
            listing_data = {key: value for key, value in listing_data.items() if key != "equip_desc"}
            listing_data.setdefault("detail_fallback_reason", str(exc))
            performance["fetch_detail_fallback_ms"] = _elapsed_ms(fallback_start)
        performance["fetch_detail_json_ms"] = _elapsed_ms(detail_start)
        expected_version = _string_or_none(listing_data.get("equip_desc_version"))
        if expected_version and version != expected_version:
            raise ParseError("\u8be6\u60c5\u6570\u636e\u7248\u672c\u4e0e\u5546\u54c1\u4fe1\u606f\u4e0d\u5339\u914d")
        summary_start = perf_counter()
        summary = _equip_summary(equip_data, listing_data)
        performance["summarize_listing_ms"] = _elapsed_ms(summary_start)
        role_start = perf_counter()
        role_analysis = analyze_role(equip_data)
        performance["analyze_role_ms"] = _elapsed_ms(role_start)
        yuhun_start = perf_counter()
        yuhun_analysis = analyze_yuhun(
            equip_data,
            include_suit_speed_tiers=False,
            include_constraint_speed_tiers=False,
            include_pve_data=False,
        )
        yuhun_analysis["speed_model"] = build_speed_client_model(yuhun_analysis.get("items") or [])
        performance["analyze_yuhun_ms"] = _elapsed_ms(yuhun_start)
        summary["yuhun"] = yuhun_analysis["summary"]
        summary["performance"] = performance
        present_start = perf_counter()
        report_view = present_report(summary, role_analysis, yuhun_analysis)
        performance["present_report_ms"] = _elapsed_ms(present_start)
        performance["total_ms"] = _elapsed_ms(total_start)
        return ListingData(
            source_url=source_url,
            item_id=item_id,
            server_id=server_id,
            detail_url=detail_url,
            detail_version=version,
            summary=summary,
            listing_data=listing_data,
            equip_data=equip_data,
            role_analysis=role_analysis,
            yuhun_analysis=yuhun_analysis,
            report_view=report_view,
            title=_string_or_none(listing_data.get("equip_name"))
            or (_string_or_none(equip_data.get("name")) if isinstance(equip_data, dict) else None),
            price=_scalar_or_none(listing_data.get("price")),
        )

    def _read_equip_detail(
        self,
        server_id: str,
        item_id: str,
        *,
        include_equip_desc: bool = False,
    ) -> dict[str, Any]:
        query_params = {
            "serverid": server_id,
            "ordersn": item_id,
            "client_type": "h5",
        }
        if not include_equip_desc:
            query_params["exclude_equip_desc"] = 1
        query = urlencode(query_params)
        endpoint = f"https://{ALLOWED_HOST}/cgi/api/get_equip_detail?{query}"
        request = Request(endpoint, data=b"", headers=self._headers("application/json"))
        try:
            with self._open_with_retry(self._public_opener, request) as response:
                validate_public_url(response.geturl())
                limit = MAX_DETAIL_BYTES if include_equip_desc else MAX_LISTING_BYTES
                body = response.read(limit + 1)
        except HTTPError as exc:
            raise ParseError(f"\u5546\u54c1\u57fa\u7840\u4fe1\u606f\u8fd4\u56de HTTP {exc.code}") from exc
        except URLError as exc:
            raise ParseError(f"\u65e0\u6cd5\u8bfb\u53d6\u5546\u54c1\u57fa\u7840\u4fe1\u606f\uff1a{_describe_network_error(exc)}") from exc
        if len(body) > (MAX_DETAIL_BYTES if include_equip_desc else MAX_LISTING_BYTES):
            raise ParseError("\u5546\u54c1\u57fa\u7840\u4fe1\u606f\u8fc7\u5927")
        try:
            payload = json.loads(body)
        except json.JSONDecodeError as exc:
            raise ParseError("\u5546\u54c1\u57fa\u7840\u4fe1\u606f\u4e0d\u662f\u5408\u6cd5 JSON") from exc
        listing_data = payload.get("equip") or payload.get("equip_data")
        if not isinstance(listing_data, dict):
            raise ParseError("\u5546\u54c1\u57fa\u7840\u4fe1\u606f\u7f3a\u5c11 equip \u5b57\u6bb5")
        return listing_data

    def _read_listing_html(self, url: str) -> ListingData:
        request = Request(url, headers=self._headers("text/html,application/xhtml+xml"))
        try:
            with self._open_with_retry(self._public_opener, request) as response:
                final_url = validate_public_url(response.geturl())
                charset = response.headers.get_content_charset() or "utf-8"
                html = response.read().decode(charset, errors="replace")
        except HTTPError as exc:
            raise ParseError(f"\u85cf\u5b9d\u9601\u9875\u9762\u8fd4\u56de HTTP {exc.code}") from exc
        except URLError as exc:
            raise ParseError(f"\u65e0\u6cd5\u8bfb\u53d6\u85cf\u5b9d\u9601\u9875\u9762\uff1a{_describe_network_error(exc)}") from exc
        return parse_listing_html(final_url, html)

    def _read_json(self, url: str) -> Any:
        request = Request(url, headers=self._headers("application/json"))
        try:
            with self._open_with_retry(self._detail_opener, request) as response:
                validate_detail_url(response.geturl())
                content_length = response.headers.get("Content-Length")
                if content_length and int(content_length) > MAX_DETAIL_BYTES:
                    raise ParseError("\u8be6\u60c5\u6570\u636e\u8fc7\u5927")
                body = response.read(MAX_DETAIL_BYTES + 1)
        except HTTPError as exc:
            raise ParseError(f"\u8be6\u60c5\u6570\u636e\u8fd4\u56de HTTP {exc.code}") from exc
        except URLError as exc:
            raise ParseError(f"\u65e0\u6cd5\u8bfb\u53d6\u8be6\u60c5\u6570\u636e\uff1a{_describe_network_error(exc)}") from exc
        if len(body) > MAX_DETAIL_BYTES:
            raise ParseError("\u8be6\u60c5\u6570\u636e\u8fc7\u5927")
        try:
            return json.loads(body)
        except json.JSONDecodeError as exc:
            raise ParseError("\u8be6\u60c5\u6570\u636e\u4e0d\u662f\u5408\u6cd5 JSON") from exc

    @staticmethod
    def _headers(accept: str) -> dict[str, str]:
        return {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/125.0.0.0 Safari/537.36"
            ),
            "Accept": accept,
            "Origin": f"https://{ALLOWED_HOST}",
            "Referer": f"https://{ALLOWED_HOST}/",
        }

    def _open_with_retry(self, opener, request: Request):
        for attempt in range(NETWORK_RETRY_ATTEMPTS):
            try:
                return opener.open(request, timeout=self.timeout)
            except HTTPError:
                raise
            except URLError as exc:
                if attempt >= NETWORK_RETRY_ATTEMPTS - 1 or not _is_retryable_url_error(exc):
                    raise
                sleep(NETWORK_RETRY_DELAYS[min(attempt, len(NETWORK_RETRY_DELAYS) - 1)])
            except (ssl.SSLError, TimeoutError, ConnectionError, OSError) as exc:
                wrapped = URLError(exc)
                if attempt >= NETWORK_RETRY_ATTEMPTS - 1 or not _is_retryable_url_error(wrapped):
                    raise wrapped from exc
                sleep(NETWORK_RETRY_DELAYS[min(attempt, len(NETWORK_RETRY_DELAYS) - 1)])


def _listing_identity_from_url(url: str) -> tuple[str | None, str | None]:
    parsed = urlparse(url)
    query = parse_qs(parsed.query)
    for key in ITEM_ID_KEYS:
        if query.get(key):
            return None, query[key][0]
    match = re.search(r"/cgi/mweb/equip/([^/]+)/([^/?#]+)", parsed.path)
    if match:
        return match.group(1), match.group(2)
    matches = re.findall(r"(?<!\d)(\d{6,})(?!\d)", parsed.path)
    return None, matches[-1] if matches else None


def _is_retryable_url_error(exc: URLError) -> bool:
    reason = getattr(exc, "reason", exc)
    if isinstance(reason, (ssl.SSLError, TimeoutError, ConnectionError)):
        return True
    text = str(reason).lower()
    return any(
        marker in text
        for marker in (
            "unexpected_eof_while_reading",
            "eof occurred",
            "connection reset",
            "connection aborted",
            "timed out",
            "timeout",
            "temporarily unavailable",
        )
    )


def _describe_network_error(exc: URLError) -> str:
    reason = getattr(exc, "reason", exc)
    text = str(reason)
    lowered = text.lower()
    if isinstance(reason, ssl.SSLError) or "unexpected_eof_while_reading" in lowered or "eof occurred" in lowered:
        return "网络 SSL 连接被对端提前断开，已自动重试仍失败，请稍后重试或换网络再试"
    if "timed out" in lowered or "timeout" in lowered:
        return "网络连接超时，已自动重试仍失败，请稍后重试"
    if "connection reset" in lowered or "connection aborted" in lowered:
        return "网络连接被中断，已自动重试仍失败，请稍后重试"
    return text


def _find_first(value: Any, keys: tuple[str, ...]) -> Any:
    if isinstance(value, dict):
        lower_keys = {str(key).lower(): item for key, item in value.items()}
        for key in keys:
            if key in lower_keys and lower_keys[key] not in (None, ""):
                return lower_keys[key]
        for child in value.values():
            match = _find_first(child, keys)
            if match not in (None, ""):
                return match
    elif isinstance(value, list):
        for child in value:
            match = _find_first(child, keys)
            if match not in (None, ""):
                return match
    return None


def _string_or_none(value: Any) -> str | None:
    return str(value) if isinstance(value, (str, int, float)) else None


def _scalar_or_none(value: Any) -> str | int | float | None:
    return value if isinstance(value, (str, int, float)) else None


def _empty_yuhun_analysis() -> dict[str, Any]:
    return {
        "summary": {},
        "speed_metrics": {},
        "landmarks": {},
        "speed_tiers": {"scattered": {"tiers": []}},
        "items": [],
        "warnings": ["完整御魂详情仍在后台加载"],
    }


HISTORY_PRICE_KEYS = (
    "price_history",
    "history_price",
    "history_prices",
    "price_log",
    "price_logs",
    "price_change_history",
    "price_history_list",
    "price_change_list",
)
BARGAIN_KEYS = (
    "can_bargain",
    "allow_bargain",
    "allow_urs_bargain",
    "bargain_enable",
    "bargain_enabled",
    "show_open_bargain_button",
    "is_bargain",
    "bargain",
)
PRICE_DROP_KEYS = ("has_price_drop", "is_price_drop", "price_drop", "price_down", "is_depreciate", "depreciate")
LISTING_TIME_KEYS = (
    "create_time",
    "create_time_desc",
    "selling_time",
    "list_time",
    "listing_time",
    "onshelf_time",
    "on_shelf_time",
    "sell_time",
    "start_time",
    "equip_create_time",
)
PUBLICITY_KEYS = ("publicity_status", "is_publicity", "publicity", "show_time", "publicity_end_time", "publicity_time")


def _equip_summary(
    equip_data: Any,
    listing_data: Any = None,
    *,
    html_nodes: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    if not isinstance(equip_data, dict):
        return {}
    listing_data = listing_data if isinstance(listing_data, dict) else {}
    other_info = listing_data.get("other_info")
    other_info = other_info if isinstance(other_info, dict) else {}
    source = {"listing": listing_data, "other_info": other_info}
    price_history = _find_first(source, HISTORY_PRICE_KEYS)
    bargain = _bool_or_none(_find_first(source, BARGAIN_KEYS))
    price = listing_data.get("price")
    price_explanation = listing_data.get("price_explanation")
    bargain_info = listing_data.get("bargain_info") if isinstance(listing_data.get("bargain_info"), dict) else {}
    price_summary = _price_summary(price_explanation, price)
    computed_bargain_range = _bargain_range_from_current_price(price) if bargain is True else None
    price_drop = _price_drop(source, price_history, price)
    if price_drop is None and price_summary["price_drop_amount"]:
        price_drop = True
    publicity_status, is_publicity = _publicity_status(source, listing_data.get("status_desc"))
    summary = {
        "name": listing_data.get("equip_name") or equip_data.get("name"),
        "level": listing_data.get("equip_level") or equip_data.get("lv"),
        "server_name": listing_data.get("server_name") or equip_data.get("origin_server_name"),
        "origin_server_name": other_info.get("origin_server_name")
        or equip_data.get("origin_server_name"),
        "price": price,
        "current_price": price,
        "current_price_yuan": _fen_to_yuan(price),
        "current_price_text": _price_text(price),
        "origin_price": price_summary["origin_price"],
        "origin_price_text": price_summary["origin_price_text"],
        "price_drop_amount": price_summary["price_drop_amount"],
        "price_drop_amount_text": price_summary["price_drop_amount_text"],
        "price_explanation": price_explanation if isinstance(price_explanation, dict) else {},
        "price_choices": _price_choices(price_explanation),
        "has_bargain": bargain,
        "bargain_count": as_int(bargain_info.get("bargain_count")),
        "bargain_range": computed_bargain_range["range"] if computed_bargain_range else bargain_info.get("range_desc") or [],
        "bargain_range_text": computed_bargain_range["range_text"] if computed_bargain_range else _bargain_range_text(bargain_info),
        "last_accept_price": bargain_info.get("last_accept_price"),
        "last_accept_price_text": _price_text(bargain_info.get("last_accept_price")),
        "has_price_drop": price_drop,
        "selling_time_ago_desc": listing_data.get("selling_time_ago_desc"),
        "listing_time": _scalar_or_none(_find_first(source, LISTING_TIME_KEYS)),
        "fair_show_end_time": listing_data.get("fair_show_end_time"),
        "pass_fair_show": listing_data.get("pass_fair_show"),
        "publicity_status": publicity_status,
        "is_publicity": is_publicity,
        "status": listing_data.get("status_desc"),
        "status_code": listing_data.get("status"),
        "description": other_info.get("desc_sumup") or listing_data.get("desc_sumup_short"),
        "basic_attrs": other_info.get("basic_attrs") or [],
        "highlights": listing_data.get("highlights") or [],
        "top_heroes": other_info.get("top_heros") or [],
        "top_skins": other_info.get("top_skins") or [],
        "sign_days": equip_data.get("sign_days"),
        "goyu": equip_data.get("goyu"),
        "soul_jade": equip_data.get("soul_jade"),
        "raw_heroes_count": _collection_size(equip_data.get("heroes")),
        "raw_boss_equips_count": _collection_size(equip_data.get("boss_equips")),
    }
    summary["page_text_context"] = build_page_text_context(
        listing_data,
        equip_data,
        html_nodes=html_nodes,
        include_matches=False,
    )
    return summary


def _bool_or_none(value: Any) -> bool | None:
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return bool(value)
    if isinstance(value, str):
        lowered = value.strip().lower()
        if lowered in {"1", "true", "yes", "y", "on", "\u662f", "\u5f00\u542f", "\u652f\u6301"}:
            return True
        if lowered in {"0", "false", "no", "n", "off", "\u5426", "\u672a\u5f00\u542f", "\u4e0d\u652f\u6301"}:
            return False
    return None


def _price_drop(source: Any, history: Any, current_price: Any) -> bool | None:
    explicit = _bool_or_none(_find_first(source, PRICE_DROP_KEYS))
    if explicit is not None:
        return explicit
    current = _number_or_none(current_price)
    if current is None:
        return None
    prices = _history_prices(history)
    if prices:
        return any(price > current for price in prices)
    price_choices = _history_prices(_find_first(source, ("price_explanation",)))
    return any(price > current for price in price_choices) if price_choices else None


def _price_summary(price_explanation: Any, current_price: Any) -> dict[str, Any]:
    choices = _price_choices(price_explanation)
    origin_price = next((item.get("price") for item in choices if item.get("type") == "origin"), None)
    if origin_price is None and choices:
        prices = [_number_or_none(item.get("price")) for item in choices]
        prices = [price for price in prices if price is not None]
        origin_price = max(prices) if prices else None
    chosen_price = None
    if isinstance(price_explanation, dict):
        chosen_price = price_explanation.get("chose_price")
    if chosen_price in (None, ""):
        chosen_price = current_price
    origin_number = _number_or_none(origin_price)
    chosen_number = _number_or_none(chosen_price)
    drop_amount = None
    if origin_number is not None and chosen_number is not None and origin_number > chosen_number:
        drop_amount = origin_number - chosen_number
    elif isinstance(price_explanation, dict):
        diff = _number_or_none(price_explanation.get("chose_price_diff"))
        if diff is not None and diff > 0:
            drop_amount = diff
    return {
        "origin_price": origin_price,
        "origin_price_text": _price_text(origin_price),
        "price_drop_amount": drop_amount,
        "price_drop_amount_text": _price_text(drop_amount),
    }


def _bargain_range_from_current_price(current_price: Any) -> dict[str, Any] | None:
    current_fen = _decimal_or_none(current_price)
    if current_fen is None or current_fen <= 0:
        return None
    current_yuan = current_fen / Decimal("100")
    min_yuan = (current_yuan * Decimal("0.8")).to_integral_value(rounding=ROUND_CEILING)
    max_yuan = (current_yuan - Decimal("1")).to_integral_value(rounding=ROUND_CEILING)
    if max_yuan <= 0:
        return None
    min_text = _whole_yuan_text(min_yuan)
    max_text = _whole_yuan_text(max_yuan)
    return {
        "min_price": int(min_yuan),
        "max_price": int(max_yuan),
        "range": [min_text, max_text],
        "range_text": f"{min_text} - {max_text}",
    }


def _bargain_range_text(bargain_info: dict[str, Any]) -> str | None:
    raw = bargain_info.get("range_desc") or bargain_info.get("bargain_range") or bargain_info.get("price_range")
    if isinstance(raw, str) and raw.strip():
        normalized = _whole_yuan_range_from_text(raw)
        return normalized or raw.strip()
    if isinstance(raw, list):
        values = [_whole_yuan_text_from_any(item) for item in raw if item not in (None, "")]
        if values:
            return " - ".join(values)
    min_text = _whole_yuan_text_from_fen(bargain_info.get("min_price") or bargain_info.get("min_bargain_price"))
    max_text = _whole_yuan_text_from_fen(bargain_info.get("max_price") or bargain_info.get("max_bargain_price"))
    if min_text and max_text:
        return f"{min_text} - {max_text}"
    return min_text or max_text


def _history_prices(value: Any) -> list[float]:
    prices: list[float] = []
    if isinstance(value, dict):
        for key, child in value.items():
            if str(key).lower() in {"price", "selling_price", "current_price", "old_price", "before_price"}:
                number = _number_or_none(child)
                if number is not None:
                    prices.append(number)
            else:
                prices.extend(_history_prices(child))
    elif isinstance(value, list):
        for child in value:
            prices.extend(_history_prices(child))
    else:
        number = _number_or_none(value)
        if number is not None:
            prices.append(number)
    return prices


def _number_or_none(value: Any) -> float | None:
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _decimal_or_none(value: Any) -> Decimal | None:
    try:
        return Decimal(str(value))
    except Exception:
        return None


def _fen_to_yuan(value: Any) -> float | None:
    number = _number_or_none(value)
    return round(number / 100, 2) if number is not None else None


def _price_text(value: Any) -> str | None:
    yuan = _fen_to_yuan(value)
    return f"\u00a5{yuan:,.2f}" if yuan is not None and yuan > 0 else None


def _whole_yuan_text(value: Decimal | int | float) -> str:
    number = int(Decimal(str(value)).to_integral_value(rounding=ROUND_CEILING))
    return f"\u00a5{number:,}"


def _whole_yuan_text_from_fen(value: Any) -> str | None:
    fen = _decimal_or_none(value)
    if fen is None or fen <= 0:
        return None
    return _whole_yuan_text(fen / Decimal("100"))


def _whole_yuan_text_from_any(value: Any) -> str:
    text = str(value)
    number = _decimal_or_none(re.sub(r"[^\d.]", "", text))
    if number is None:
        return text
    if number > Decimal("1000000"):
        number = number / Decimal("100")
    return _whole_yuan_text(number)


def _whole_yuan_range_from_text(value: str) -> str | None:
    numbers = re.findall(r"\d+(?:\.\d+)?", value.replace(",", ""))
    if not numbers:
        return None
    return " - ".join(_whole_yuan_text(Decimal(number)) for number in numbers[:2])


def _price_choices(value: Any) -> list[dict[str, Any]]:
    if not isinstance(value, dict):
        return []
    choices = value.get("choice_list")
    if not isinstance(choices, list):
        return []
    result = []
    for choice in choices:
        if not isinstance(choice, dict):
            continue
        price = choice.get("price")
        result.append(
            {
                "price": price,
                "price_text": _price_text(price),
                "type": choice.get("type"),
                "label": choice.get("label"),
            }
        )
    return result


def _publicity_status(source: Any, status_desc: Any) -> tuple[Any, bool | None]:
    explicit_flag = _find_first(source, ("is_publicity", "publicity"))
    is_publicity = _bool_or_none(explicit_flag)
    if is_publicity is not None:
        return ("\u516c\u793a\u671f" if is_publicity else "\u975e\u516c\u793a\u671f"), is_publicity
    explicit = _find_first(source, PUBLICITY_KEYS)
    if _scalar_or_none(explicit) not in (None, ""):
        text = str(explicit)
        return text, "\u516c\u793a" in text
    if isinstance(status_desc, str) and "\u516c\u793a" in status_desc:
        return status_desc, True
    return None, None


def _collection_size(value: Any) -> int:
    return len(value) if isinstance(value, (dict, list)) else 0


def _elapsed_ms(start: float) -> float:
    return round((perf_counter() - start) * 1000, 2)
