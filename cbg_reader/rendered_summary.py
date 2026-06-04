from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from .reader import ParseError, validate_public_url


RENDERED_SUMMARY_DIR = Path(".local") / "rendered_summaries"
YZG_ENABLED_TEXT = "\u66dc\u4e4b\u9601\u5df2\u5f00\u542f"

CLICK_ASSET_TAB_JS = r"""
() => {
  const clean = (value) => String(value || "").replace(/\s+/g, " ").trim();
  const candidates = Array.from(document.querySelectorAll(".tabs .item, .tab .item, [role='tab'], a, button"));
  const assetTab = candidates.find((element) => clean(element.textContent) === "资产")
    || candidates.find((element) => clean(element.textContent).includes("资产"));
  if (assetTab) {
    assetTab.click();
    return { clicked: true, text: clean(assetTab.textContent) };
  }

  const tabs = Array.from(document.querySelectorAll(".tabs .item"));
  if (tabs[2]) {
    tabs[2].click();
    return { clicked: true, text: clean(tabs[2].textContent), fallback: "third-tab" };
  }

  const assetContent = document.querySelector(".product-content.content-asset, [name='asset']");
  if (assetContent) {
    assetContent.scrollIntoView({ block: "start" });
    return { clicked: false, targetFound: true };
  }
  return { clicked: false, targetFound: false };
}
"""

CAPTURE_YZG_JS = rf"""
() => {{
  const enabledText = "{YZG_ENABLED_TEXT}";
  const clean = (value) => String(value || "").replace(/\s+/g, " ").trim();
  const statusRoots = Array.from(document.querySelectorAll(".yzg-status, yzg-status"));

  const sections = statusRoots.map((statusRoot) => {{
    const module = statusRoot.closest(".module") || statusRoot.parentElement || statusRoot;
    const titleElement = module.querySelector(".title");
    const title = clean(titleElement && titleElement.textContent);

    const items = Array.from(module.querySelectorAll("ul > li")).map((li) => {{
      const nameElement = li.querySelector("span.name") || li.querySelector("span");
      const image = li.querySelector("img");
      const name = clean(nameElement && nameElement.textContent);
      return {{
        name,
        text: clean(li.textContent),
        className: li.className || "",
        image: image ? image.src : "",
      }};
    }}).filter((item) => item.name || item.text);

    return {{
      title,
      statusText: clean(statusRoot.textContent),
      text: clean(module.textContent),
      className: statusRoot.className || "",
      contents: items.map((item) => item.name || item.text).filter(Boolean),
      items,
    }};
  }});

  const enabledSection = sections.find((section) => section.statusText.includes(enabledText)) || null;
  return {{
    found: sections.length > 0,
    enabled: Boolean(enabledSection),
    statusText: enabledSection ? enabledSection.statusText : (sections[0] ? sections[0].statusText : ""),
    contents: enabledSection ? enabledSection.contents : [],
    items: enabledSection ? enabledSection.items : [],
    sections,
  }};
}}
"""

CAPTURE_KV_LISTS_JS = r"""
() => {
  const clean = (value) => String(value || "").replace(/\s+/g, " ").trim();
  const cssPath = (element) => {
    const parts = [];
    let current = element;
    while (current && current.nodeType === Node.ELEMENT_NODE && current !== document.documentElement) {
      const tag = current.tagName.toLowerCase();
      const id = current.id ? `#${current.id}` : "";
      const className = typeof current.className === "string"
        ? current.className.trim().split(/\s+/).filter(Boolean).slice(0, 3).map((name) => `.${name}`).join("")
        : "";
      parts.unshift(`${tag}${id}${className}`);
      current = current.parentElement;
    }
    return parts.join(">");
  };
  const nearestTitle = (element) => {
    const module = element.closest(".module, section, .product-content, .list-block, .panel");
    if (!module) return "";
    const title = module.querySelector(".title, h1, h2, h3, h4");
    return clean(title && title.textContent);
  };
  const directChildren = (root) => {
    const children = Array.from(root.children || []).filter((child) => clean(child.textContent));
    if (children.length) return children;
    return Array.from(root.querySelectorAll("li, .item, .kv-item")).filter((child) => clean(child.textContent));
  };
  const parseItem = (element) => {
    const labelElement = element.querySelector(".key, .label, .name, dt");
    const valueElement = element.querySelector(".value, .val, .num, dd");
    let label = clean(labelElement && labelElement.textContent);
    let value = clean(valueElement && valueElement.textContent);

    const parts = Array.from(element.querySelectorAll("span, em, strong, b, i, label, dt, dd"))
      .map((node) => clean(node.textContent))
      .filter(Boolean);
    if ((!label || !value) && parts.length >= 2) {
      label = label || parts[0];
      value = value || parts.slice(1).join(" ");
    }

    const text = clean(element.textContent);
    if ((!label || !value) && text) {
      const separators = ["：", ":", " "];
      for (const separator of separators) {
        const index = text.indexOf(separator);
        if (index > 0 && index < text.length - 1) {
          label = label || clean(text.slice(0, index));
          value = value || clean(text.slice(index + separator.length));
          break;
        }
      }
    }

    const image = element.querySelector("img");
    return {
      label,
      value,
      text,
      className: element.className || "",
      image: image ? image.src : "",
      path: cssPath(element),
    };
  };

  const lists = Array.from(document.querySelectorAll(".kv-list.cols-2, .kv-list.cols_2, .kv-list[class*='cols-2']"))
    .map((root, index) => {
      const items = directChildren(root).map(parseItem).filter((item) => item.label || item.value || item.text);
      return {
        index,
        title: nearestTitle(root),
        className: root.className || "",
        path: cssPath(root),
        text: clean(root.textContent),
        items,
      };
    })
    .filter((list) => list.items.length || list.text);

  return {
    count: lists.length,
    lists,
  };
}
"""


def crawl_rendered_summary(
    url: str,
    *,
    headed: bool = False,
    wait_ms: int = 8000,
    timeout_ms: int = 60000,
) -> dict[str, Any]:
    validate_public_url(url)
    try:
        from playwright.sync_api import sync_playwright
    except ImportError as exc:
        raise RuntimeError(
            "缺少 Playwright，无法爬取页面渲染内容。请先运行："
            "python -m pip install playwright && python -m playwright install chromium"
        ) from exc

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=not headed)
        page = browser.new_page(
            viewport={"width": 1365, "height": 1600},
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                "(KHTML, like Gecko) Chrome/126.0 Safari/537.36"
            ),
        )
        page.goto(url, wait_until="domcontentloaded", timeout=timeout_ms)
        page.wait_for_timeout(wait_ms)
        _wait_network_idle(page)

        initial_kv_lists = page.evaluate(CAPTURE_KV_LISTS_JS)
        _click_asset_tab(page)

        yzg = page.evaluate(CAPTURE_YZG_JS)
        asset_kv_lists = page.evaluate(CAPTURE_KV_LISTS_JS)
        final_url = page.url
        title = page.title()
        browser.close()

    payload = {
        "schema_version": "rendered-summary:v1",
        "source_url": url,
        "url": final_url,
        "title": title,
        "captured_at": datetime.now(UTC).isoformat(),
        "yzg": yzg,
        "kv_lists": merge_kv_results(initial_kv_lists, asset_kv_lists),
    }
    saved = save_rendered_summary(payload)
    public_payload = public_rendered_summary(payload)
    public_payload["saved"] = {"file": saved["file"]}
    return public_payload


def merge_kv_results(*results: dict[str, Any]) -> dict[str, Any]:
    lists: list[dict[str, Any]] = []
    items: list[dict[str, Any]] = []
    seen_lists: set[str] = set()
    seen_items: set[str] = set()

    for result in results:
        if not isinstance(result, dict):
            continue
        for kv_list in result.get("lists") or []:
            key = f"{kv_list.get('title', '')}|{kv_list.get('className', '')}|{kv_list.get('text', '')}"
            if key not in seen_lists:
                seen_lists.add(key)
                lists.append(kv_list)
            for item in kv_list.get("items") or []:
                item_key = (
                    f"{kv_list.get('title', '')}|{item.get('label', '')}|"
                    f"{item.get('value', '')}|{item.get('text', '')}"
                )
                if item_key in seen_items:
                    continue
                seen_items.add(item_key)
                items.append(_public_kv_item(item, title=str(kv_list.get("title") or "")))

    return {
        "count": len(lists),
        "item_count": len(items),
        "lists": [_public_kv_list(item) for item in lists],
        "items": items,
    }


def public_rendered_summary(payload: dict[str, Any]) -> dict[str, Any]:
    yzg = payload.get("yzg") if isinstance(payload.get("yzg"), dict) else {}
    kv_lists = payload.get("kv_lists") if isinstance(payload.get("kv_lists"), dict) else {}
    public_kv = {
        "count": kv_lists.get("count", 0),
        "item_count": kv_lists.get("item_count", 0),
        "items": [
            item
            for item in (_public_kv_item(item) for item in kv_lists.get("items") or [])
            if _is_public_kv_item(item)
        ],
        "lists": [
            item
            for item in (_public_kv_list(item) for item in kv_lists.get("lists") or [])
            if item.get("items")
        ],
    }
    public_kv["count"] = len(public_kv["lists"])
    public_kv["item_count"] = len(public_kv["items"])
    return {
        "schema_version": payload.get("schema_version") or "rendered-summary:v1",
        "title": payload.get("title"),
        "captured_at": payload.get("captured_at"),
        "yzg": {
            "found": bool(yzg.get("found")),
            "enabled": bool(yzg.get("enabled")),
            "statusText": yzg.get("statusText") or "",
            "contents": [str(item) for item in yzg.get("contents") or [] if str(item).strip()],
            "items": [
                {"name": str(item.get("name") or item.get("text") or "")}
                for item in yzg.get("items") or []
                if str(item.get("name") or item.get("text") or "").strip()
            ],
        },
        "kv_lists": public_kv,
    }


def _public_kv_list(kv_list: dict[str, Any]) -> dict[str, Any]:
    title = _public_text(kv_list.get("title"))
    items = [
        item
        for item in (_public_kv_item(item, title=title) for item in kv_list.get("items") or [])
        if _is_public_kv_item(item)
    ]
    return {
        "index": kv_list.get("index", 0),
        "title": title,
        "items": items,
    }


def _public_kv_item(item: dict[str, Any], *, title: str = "") -> dict[str, str]:
    label = _public_text(item.get("label") or item.get("text"))
    value = _public_text(item.get("value"))
    item_title = _public_text(title or item.get("title"))
    result = {"label": label, "value": value}
    if item_title:
        result["title"] = item_title
    return result


def _is_public_kv_item(item: dict[str, Any]) -> bool:
    return bool(item.get("label")) and not _is_noise_text(str(item.get("label") or ""))


def _public_text(value: Any) -> str:
    text = str(value or "").replace("\xa0", " ").strip()
    return "" if _is_noise_text(text) else text


def _is_noise_text(text: str) -> bool:
    normalized = text.strip()
    if not normalized:
        return False
    return (
        "查看全部" in normalized
        or "aria-label" in normalized
        or normalized in {"账号关键指标", "账号关键纸标"}
    )


def save_rendered_summary(payload: dict[str, Any], directory: Path = RENDERED_SUMMARY_DIR) -> dict[str, str]:
    source_url = str(payload.get("source_url") or payload.get("url") or "")
    if not source_url:
        raise ParseError("缺少 source_url，无法保存渲染结果")
    directory.mkdir(parents=True, exist_ok=True)
    file_name = f"{_safe_listing_name(source_url)}-{hashlib.sha1(source_url.encode('utf-8')).hexdigest()[:10]}.json"
    path = directory / file_name
    saved = {"file": file_name, "path": path.as_posix()}
    path.write_text(json.dumps({**payload, "saved": saved}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return saved


def _click_asset_tab(page: Any) -> None:
    try:
        page.evaluate(CLICK_ASSET_TAB_JS)
        page.wait_for_timeout(3000)
        try:
            page.wait_for_selector(".product-content.content-asset, .yzg-status, yzg-status", timeout=15000)
        except Exception:
            pass
        _wait_network_idle(page)
    except Exception:
        pass


def _wait_network_idle(page: Any) -> None:
    try:
        page.wait_for_load_state("networkidle", timeout=10000)
    except Exception:
        pass


def _safe_listing_name(url: str) -> str:
    parsed = urlparse(url)
    parts = [part for part in parsed.path.split("/") if part]
    order_sn = parts[-1] if parts else "rendered-summary"
    return "".join(char if char.isalnum() or char in "-_" else "-" for char in order_sn)[:90]
