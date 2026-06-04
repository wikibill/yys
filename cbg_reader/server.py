from __future__ import annotations

import argparse
import json
import mimetypes
import webbrowser
from gzip import compress
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from time import perf_counter
from typing import Any, Sequence
from urllib.parse import urlsplit

from .analysis.yuhun.damage import pve_data_metrics
from .analysis.page_text import build_page_text_context, page_text_evidence
from .reader import CbgReader, ListingData, ParseError
from .rendered_summary import crawl_rendered_summary
from .yuhun import build_speed_client_model, build_speed_tiers

STATIC_DIR = Path(__file__).with_name("static")
APP_DIR = STATIC_DIR / "app"
DETAIL_SECTIONS = {"assets", "heroes", "skins", "hunlings", "frames", "honors"}
MAX_REQUEST_BYTES = 16_384
MAX_PAGE_SIZE = 200


def _elapsed_ms(start: float) -> float:
    return round((perf_counter() - start) * 1000, 3)


def load_index_html() -> str:
    app_index = APP_DIR / "index.html"
    path = app_index if app_index.exists() else STATIC_DIR / "index.html"
    return path.read_text(encoding="utf-8")


class RequestHandler(BaseHTTPRequestHandler):
    reader = CbgReader()

    def do_GET(self) -> None:
        path = self._path()
        if path in {"/", "/index.html"}:
            self._send_html(200, load_index_html())
            return
        if path == "/health":
            self._send_json(200, {"status": "ok"})
            return
        if path == "/favicon.ico":
            self._send_body(204, "image/x-icon", b"")
            return
        if path.startswith("/assets/"):
            if self._send_static_asset(path):
                return
            self._send_json(404, {"error": "asset not found"})
            return
        if path.startswith("/api/"):
            self._send_json(405, {"error": "请使用 POST 提交 JSON"})
            return
        self._send_html(200, load_index_html())

    def do_POST(self) -> None:
        path = self._path()
        try:
            payload = self._read_payload()
            if path == "/api/rendered-summary":
                self._send_json(200, _rendered_summary_payload(payload))
                return
            result = self._read_listing(
                payload,
                quick=path == "/api/report/quick" or (path == "/api/report/page-text" and bool(payload.get("quick"))),
            )
            if path == "/api/parse":
                self._send_json(200, result.to_dict(compact=bool(payload.get("compact"))))
                return
            if path == "/api/report/quick":
                response = _report_payload(result)
                response["partial"] = True
                self._send_json(200, response)
                return
            if path == "/api/report":
                self._send_json(200, _report_payload(result))
                return
            if path == "/api/report/ai-context":
                self._send_json(200, _ai_context_payload(result))
                return
            if path == "/api/report/section":
                self._send_json(200, _section_payload(result, payload))
                return
            if path == "/api/report/page-text":
                self._send_json(200, _page_text_payload(result, payload))
                return
            if path == "/api/report/speed-model":
                self._send_json(200, build_speed_client_model(result.yuhun_analysis.get("items") or []))
                return
            if path == "/api/report/speed-tiers":
                self._send_json(200, _speed_tier_payload(result, payload))
                return
            if path == "/api/report/yuhun-items":
                self._send_json(200, _yuhun_items_payload(result, payload))
                return
            if path in {"/api/report/pve-data", "/api/report/output-damage"}:
                self._send_json(200, _pve_data_payload(result))
                return
            self._send_json(404, {"error": "not found", "homepage": "/"})
        except (json.JSONDecodeError, UnicodeDecodeError):
            self._send_json(400, {"error": "请求体必须是 JSON"})
        except (ParseError, ValueError) as exc:
            self._send_json(400, {"error": str(exc)})
        except RuntimeError as exc:
            self._send_json(500, {"error": str(exc)})

    def _read_payload(self) -> dict[str, Any]:
        length = int(self.headers.get("Content-Length", "0"))
        if length <= 0 or length > MAX_REQUEST_BYTES:
            raise ParseError("请求体大小不合法")
        payload = json.loads(self.rfile.read(length))
        if not isinstance(payload, dict):
            raise ParseError("请求体必须是 JSON 对象")
        return payload

    def _read_listing(self, payload: dict[str, Any], *, quick: bool = False) -> ListingData:
        url = payload.get("url")
        if not isinstance(url, str) or not url.strip():
            raise ParseError("请提供 url 字段")
        if quick:
            return self.reader.read_quick(url.strip())
        return self.reader.read(url.strip())

    def _path(self) -> str:
        return urlsplit(self.path).path.rstrip("/") or "/"

    def _send_static_asset(self, path: str) -> bool:
        relative = Path(path.removeprefix("/"))
        candidate = (APP_DIR / relative).resolve()
        if APP_DIR.resolve() not in candidate.parents or not candidate.is_file():
            return False
        content_type = mimetypes.guess_type(candidate.name)[0] or "application/octet-stream"
        self._send_body(200, content_type, candidate.read_bytes())
        return True

    def _send_json(self, status: int, payload: Any) -> None:
        body = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        headers = {}
        if len(body) >= 1024 and "gzip" in self.headers.get("Accept-Encoding", ""):
            body = compress(body, compresslevel=5)
            headers = {"Content-Encoding": "gzip", "Vary": "Accept-Encoding"}
        self._send_body(status, "application/json; charset=utf-8", body, headers)

    def _send_html(self, status: int, html: str) -> None:
        self._send_body(status, "text/html; charset=utf-8", html.encode("utf-8"))

    def _send_body(
        self,
        status: int,
        content_type: str,
        body: bytes,
        headers: dict[str, str] | None = None,
    ) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        for key, value in (headers or {}).items():
            self.send_header(key, value)
        self.end_headers()
        self.wfile.write(body)


def _report_payload(result: ListingData) -> dict[str, Any]:
    return {
        "item_id": result.item_id,
        "server_id": result.server_id,
        "detail_version": result.detail_version,
        "report_view": result.report_view,
    }


def _rendered_summary_payload(payload: dict[str, Any]) -> dict[str, Any]:
    url = payload.get("url")
    if not isinstance(url, str) or not url.strip():
        raise ParseError("请提供 url 字段")
    wait_ms = max(1000, min(30000, int(payload.get("wait_ms") or 8000)))
    return crawl_rendered_summary(url.strip(), wait_ms=wait_ms)


def _ai_context_payload(result: ListingData) -> dict[str, Any]:
    view = result.report_view
    tiers = ((view.get("yuhun") or {}).get("default_speed_tiers") or {}).get("tiers") or []
    return {
        "schema_version": "ai-context-v1",
        "item_id": result.item_id,
        "server_id": result.server_id,
        "source_url": result.source_url,
        "detail_version": result.detail_version,
        "summary": {
            "role_name": (view.get("overview") or {}).get("name"),
            "price": ((view.get("overview") or {}).get("listing") or {}).get("current_price_text"),
            "draw_power": (view.get("assets") or {}).get("draw_power", {}).get("total"),
            "top_speed": (tiers[0] if tiers else {}).get("total_speed"),
            "pve_average_panels": [
                {"key": item.get("key"), "label": item.get("label"), "average_panel": item.get("average_panel")}
                for item in ((view.get("pve") or {}).get("profiles") or [])
            ],
            "uncollected_ticket_count": (view.get("heroes") or {}).get("uncollected_ticket_count"),
            "missing_gallery_count": (view.get("heroes") or {}).get("missing_count"),
            "valuable_frame_count": len((view.get("frames") or {}).get("valuable") or []),
            "onmyoji_count": (view.get("yinyangshu") or {}).get("onmyoji_count", 0),
        },
        "report_view": view,
        "capabilities": [
            "account_overview",
            "asset_draw_power",
            "hero_gallery_gap",
            "skin_gap_summary",
            "speed_tiers",
            "full_speed_yuhun",
            "pve_output_panel",
            "hunling_skills",
            "yinyangshu_progress",
        ],
        "notes": ["仅包含藏宝阁公开数据。"],
    }


def _section_payload(result: ListingData, payload: dict[str, Any]) -> dict[str, Any]:
    section = str(payload.get("section") or "")
    if section not in DETAIL_SECTIONS:
        raise ValueError("不支持的 section")
    return {"section": section, "data": result.role_analysis.get(section) or {}}


def _page_text_payload(result: ListingData, payload: dict[str, Any]) -> dict[str, Any]:
    section = payload.get("section")
    if section is not None:
        section = str(section)
    limit = max(1, min(MAX_PAGE_SIZE, int(payload.get("limit") or MAX_PAGE_SIZE)))
    context = result.summary.get("page_text_context") if isinstance(result.summary, dict) else {}
    context = context if isinstance(context, dict) else {}
    if not context.get("matches"):
        context = build_page_text_context(
            result.listing_data or {},
            result.equip_data,
            html_nodes=context.get("nodes") or [],
            include_matches=True,
        )
    evidence = page_text_evidence(context, section, limit=limit)
    return {
        "item_id": result.item_id,
        "server_id": result.server_id,
        "detail_version": result.detail_version,
        "page_text": evidence,
    }


def _speed_tier_payload(result: ListingData, payload: dict[str, Any]) -> dict[str, Any]:
    return build_speed_tiers(
        result.yuhun_analysis.get("items") or [],
        category=str(payload.get("category") or "scattered"),
        tier_count=int(payload.get("tier_count") or 3),
        suit_name=payload.get("suit"),
    )


def _yuhun_items_payload(result: ListingData, payload: dict[str, Any]) -> dict[str, Any]:
    total_start = perf_counter()
    page = max(1, int(payload.get("page") or 1))
    page_size = max(1, min(MAX_PAGE_SIZE, int(payload.get("page_size") or 100)))
    suit = payload.get("suit")
    position = int(payload.get("position") or 0)
    source_items = result.yuhun_analysis.get("items") or []
    items = source_items
    filter_start = perf_counter()
    if suit:
        items = [item for item in items if item.get("name") == suit]
    if position:
        items = [item for item in items if item.get("position") == position]
    filter_ms = _elapsed_ms(filter_start)
    offset = (page - 1) * page_size
    slice_start = perf_counter()
    page_items = items[offset : offset + page_size]
    slice_ms = _elapsed_ms(slice_start)
    return {
        "page": page,
        "page_size": page_size,
        "total": len(items),
        "items": page_items,
        "performance": {
            "total_ms": _elapsed_ms(total_start),
            "filter_yuhun_items_ms": filter_ms,
            "slice_yuhun_items_ms": slice_ms,
            "source_item_count": len(source_items),
            "filtered_item_count": len(items),
        },
    }


def _pve_data_payload(result: ListingData) -> dict[str, Any]:
    total_start = perf_counter()
    analysis = result.yuhun_analysis
    with result.analysis_lock:
        cache_hit = "pve_data" in analysis
        compute_start = perf_counter()
        if not cache_hit:
            analysis["pve_data"] = pve_data_metrics(analysis.get("items") or [])
        compute_ms = _elapsed_ms(compute_start)
        payload = dict(analysis["pve_data"])
        payload["performance"] = {
            "cache_hit": cache_hit,
            "total_ms": _elapsed_ms(total_start),
            "compute_pve_ms": compute_ms,
            "source_item_count": len(analysis.get("items") or []),
        }
        return payload


def _server_url(host: str, port: int) -> str:
    return f"http://{host}:{port}"


def _bind_error_message(host: str, port: int, error: OSError) -> str:
    return (
        f"本地预览服务启动失败：无法监听 {host}:{port}。\n"
        f"原因：{error}\n"
        f"如果端口被占用，可以改用：python -m cbg_reader.server --port {port + 1} --open"
    )


def serve(host: str = "127.0.0.1", port: int = 8000, *, open_browser: bool = False) -> None:
    server = ThreadingHTTPServer((host, port), RequestHandler)
    url = _server_url(host, port)
    print(f"CBG reader listening on {url}")
    if open_browser:
        webbrowser.open(url)
    server.serve_forever()


def _build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="启动阴阳师藏宝阁账号报告本地预览服务")
    parser.add_argument("--host", default="127.0.0.1", help="监听地址，默认 127.0.0.1")
    parser.add_argument("--port", default=8000, type=int, help="监听端口，默认 8000")
    parser.add_argument("--open", action="store_true", help="启动后自动打开页面")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = _build_arg_parser()
    args = parser.parse_args(argv)
    try:
        serve(args.host, args.port, open_browser=args.open)
    except OSError as exc:
        parser.exit(1, _bind_error_message(args.host, args.port, exc) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
