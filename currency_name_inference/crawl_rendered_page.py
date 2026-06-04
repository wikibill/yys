from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

from .infer import extract_asset_content_items, infer_currency_names, load_detail_payload, normalize_detail_payload


CAPTURE_JS = r"""
() => {
  const skipTags = new Set(["SCRIPT", "STYLE", "NOSCRIPT", "TEMPLATE", "SVG", "CANVAS"]);
  const clean = (text) => String(text || "").replace(/\s+/g, " ").trim();
  const cssPath = (element) => {
    const parts = [];
    let current = element;
    while (current && current.nodeType === Node.ELEMENT_NODE && current !== document.documentElement) {
      const tag = current.tagName.toLowerCase();
      const id = current.id ? `#${current.id}` : "";
      parts.unshift(`${tag}${id}`);
      current = current.parentElement;
    }
    return parts.join(">");
  };
  const nearestSectionTitle = (element) => {
    const section = element.closest("section");
    if (!section) return "";
    const heading = section.querySelector("h1,h2,h3,h4,.title,.section-title");
    return clean(heading && heading.textContent);
  };
  const elements = [];
  const liItems = [];
  for (const element of document.body.querySelectorAll("*")) {
    if (skipTags.has(element.tagName)) continue;
    const item = {
      tag: element.tagName.toLowerCase(),
      id: element.id || "",
      className: element.className || "",
      path: cssPath(element),
      text: clean(element.textContent),
    };
    elements.push(item);
    if (element.tagName === "LI" && element.id) {
      liItems.push({ ...item, sectionTitle: nearestSectionTitle(element) });
    }
  }
  const nodes = [];
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT, {
    acceptNode(node) {
      const parent = node.parentElement;
      if (!parent || skipTags.has(parent.tagName)) return NodeFilter.FILTER_REJECT;
      return clean(node.nodeValue) ? NodeFilter.FILTER_ACCEPT : NodeFilter.FILTER_REJECT;
    },
  });
  while (walker.nextNode()) {
    const node = walker.currentNode;
    const parent = node.parentElement;
    nodes.push({
      path: parent ? cssPath(parent) : "",
      text: clean(node.nodeValue),
    });
  }
  const collectAssetSections = () => {
    const root = document.querySelector("div.product-content.content-asset");
    if (!root) {
      return { found: false, html: "", modules: [] };
    }
    const modules = [];
    for (const module of root.querySelectorAll("div.module")) {
      const title = module.querySelector("div.title");
      const sections = [];
      for (const section of module.querySelectorAll("section")) {
        const sectionElements = [];
        for (const element of section.querySelectorAll("*")) {
          if (skipTags.has(element.tagName)) continue;
          sectionElements.push({
            tag: element.tagName.toLowerCase(),
            id: element.id || "",
            className: element.className || "",
            path: cssPath(element),
            text: clean(element.textContent),
          });
        }
        sections.push({
          path: cssPath(section),
          html: section.outerHTML,
          text: clean(section.textContent),
          elements: sectionElements,
        });
      }
      modules.push({
        title: clean(title && title.textContent),
        path: cssPath(module),
        html: module.outerHTML,
        text: clean(module.textContent),
        sections,
      });
    }
    return { found: true, html: root.outerHTML, modules };
  };
  return {
    url: location.href,
    title: document.title,
    captured_at: new Date().toISOString(),
    html: document.documentElement.outerHTML,
    elements,
    nodes,
    liItems,
    assetContent: collectAssetSections(),
  };
}
"""


def main() -> None:
    parser = argparse.ArgumentParser(description="Render a CBG page with Playwright and export every DOM node.")
    parser.add_argument("url", help="Official CBG listing URL.")
    parser.add_argument("--out", default="rendered_dom.json", help="Output rendered DOM JSON path.")
    parser.add_argument("--json-file", help="Optional equip_desc JSON. When provided, run inference after crawling.")
    parser.add_argument("--desc-out", default="equip_desc.json", help="Where to save captured equip_desc JSON.")
    parser.add_argument("--infer-out", default="currency_name_result.json", help="Inference output JSON path.")
    parser.add_argument("--wait-ms", type=int, default=8000, help="Extra wait after domcontentloaded.")
    parser.add_argument("--headed", action="store_true", help="Show browser window.")
    parser.add_argument("--no-asset-tab", action="store_true", help="Do not click the asset tab before capture.")
    parser.add_argument("--install-playwright", action="store_true", help="Install playwright and Chromium first.")
    args = parser.parse_args()

    if args.install_playwright:
        _install_playwright()

    try:
        from playwright.sync_api import sync_playwright
    except ImportError as exc:
        raise SystemExit(
            "缺少 playwright。请先运行：\n"
            "  python -m pip install playwright\n"
            "  python -m playwright install chromium\n"
            "或在本脚本加参数：--install-playwright"
        ) from exc

    captured_detail_payload: dict[str, Any] | None = None
    captured_detail_url = ""

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=not args.headed)
        page = browser.new_page(
            viewport={"width": 1365, "height": 1600},
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                "(KHTML, like Gecko) Chrome/126.0 Safari/537.36"
            ),
        )

        def handle_response(response: Any) -> None:
            nonlocal captured_detail_payload, captured_detail_url
            if captured_detail_payload is not None:
                return
            if not _is_detail_response_url(response.url):
                return
            payload = _response_json(response)
            detail_payload = normalize_detail_payload(payload)
            if not _looks_like_detail_payload(detail_payload):
                return
            captured_detail_payload = detail_payload
            captured_detail_url = response.url

        page.on("response", handle_response)
        page.goto(args.url, wait_until="domcontentloaded", timeout=60_000)
        page.wait_for_timeout(args.wait_ms)
        try:
            page.wait_for_load_state("networkidle", timeout=10_000)
        except Exception:
            pass
        if not args.no_asset_tab and _click_asset_tab(page):
            page.wait_for_timeout(5000)
            try:
                page.wait_for_load_state("networkidle", timeout=10_000)
            except Exception:
                pass
        payload = page.evaluate(CAPTURE_JS)
        browser.close()

    Path(args.out).write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"已导出渲染 DOM: {args.out}")
    print(
        "节点: "
        f"elements={len(payload.get('elements') or [])}, "
        f"textNodes={len(payload.get('nodes') or [])}, "
        f"liItems={len(payload.get('liItems') or [])}"
    )
    asset_content = payload.get("assetContent") or {}
    if asset_content.get("found"):
        print(f"资产区域: modules={len(asset_content.get('modules') or [])}")
    else:
        print("资产区域: 未找到 div.product-content.content-asset")

    asset_content = payload.get("assetContent") or {}
    asset_result = extract_asset_content_items(asset_content)
    detail_payload = _resolve_detail_payload(args, captured_detail_payload, captured_detail_url)
    if detail_payload is None:
        if asset_result.get("item_count"):
            Path(args.infer_out).write_text(json.dumps(asset_result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            print(f"已输出资产 DOM 解析结果: {args.infer_out}")
            print(f"资产项: {asset_result.get('item_count')}")
        return

    asset_content = payload.get("assetContent") or {}
    html_for_inference = asset_content.get("html") or payload.get("html") or ""
    result = infer_currency_names(html_for_inference, detail_payload)
    result["asset_content"] = asset_result
    Path(args.infer_out).write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"已输出推理结果: {args.infer_out}")
    print(
        f"确认映射: {len(result.get('confirmed_labels') or {})}, "
        f"歧义: {len(result.get('ambiguous_matches') or {})}"
    )


def _resolve_detail_payload(
    args: argparse.Namespace,
    captured_detail_payload: dict[str, Any] | None,
    captured_detail_url: str,
) -> dict[str, Any] | None:
    json_file = Path(args.json_file) if args.json_file else None
    if json_file and json_file.exists():
        return load_detail_payload(json_file)

    if captured_detail_payload is not None:
        desc_out = json_file or Path(args.desc_out)
        desc_out.write_text(json.dumps(captured_detail_payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"已从页面响应捕获详情 JSON: {desc_out}")
        if captured_detail_url:
            print(f"详情响应: {captured_detail_url}")
        return captured_detail_payload

    if args.json_file:
        print(f"未找到详情 JSON 文件，已跳过推理: {args.json_file}")
        print("请提供真实 get_equip_desc 响应 JSON，或重新运行并等待页面详情接口完成。")
    return None


def _install_playwright() -> None:
    subprocess.check_call([sys.executable, "-m", "pip", "install", "playwright"])
    subprocess.check_call([sys.executable, "-m", "playwright", "install", "chromium"])


def _click_asset_tab(page: Any) -> bool:
    try:
        return bool(
            page.evaluate(
                """
                () => {
                  const tabs = Array.from(document.querySelectorAll(".tabs .item"));
                  const assetTab = tabs[2];
                  if (!assetTab) return false;
                  assetTab.click();
                  return true;
                }
                """
            )
        )
    except Exception:
        return False


def _is_detail_response_url(url: str) -> bool:
    lowered = url.lower()
    return (
        "get_equip_desc" in lowered
        or "gz_desc" in lowered
        or "equip_desc" in lowered
        or "role_desc" in lowered
    )


def _response_json(response: Any) -> Any:
    try:
        return response.json()
    except Exception:
        pass
    try:
        return json.loads(response.text())
    except Exception:
        return None


def _looks_like_detail_payload(payload: dict[str, Any]) -> bool:
    if not isinstance(payload, dict) or not payload:
        return False
    detail_keys = {
        "cbg_currency_list",
        "currency_list",
        "inventory",
        "equips",
        "heroes",
        "skins",
        "role",
        "equip",
        "equip_desc",
    }
    return any(key in payload for key in detail_keys)


if __name__ == "__main__":
    main()
