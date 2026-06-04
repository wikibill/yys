from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path
from typing import Any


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
    const title = clean(module.querySelector(".title") && module.querySelector(".title").textContent);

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
      html: module.outerHTML,
    }};
  }});

  const enabledSection = sections.find((section) => section.statusText.includes(enabledText)) || null;
  return {{
    url: location.href,
    title: document.title,
    captured_at: new Date().toISOString(),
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
    items: lists.flatMap((list) => list.items.map((item) => ({
      ...item,
      listIndex: list.index,
      title: list.title,
    }))),
  };
}
"""


def main() -> None:
    configure_stdio()

    parser = argparse.ArgumentParser(description="Standalone crawler for rendered CBG page content.")
    parser.add_argument(
        "url",
        nargs="?",
        help="CBG listing URL. If omitted, the script will prompt for it.",
    )
    parser.add_argument("--out", help="Optional JSON output path.")
    parser.add_argument("--wait-ms", type=int, default=8000, help="Extra wait after DOM is loaded.")
    parser.add_argument("--timeout-ms", type=int, default=60000, help="Page navigation timeout.")
    parser.add_argument("--headed", action="store_true", help="Show browser window for debugging.")
    parser.add_argument("--install-playwright", action="store_true", help="Install Playwright and Chromium.")
    args = parser.parse_args()

    url = args.url or input("请输入藏宝阁链接: ").strip()
    if not url:
        raise SystemExit("未输入藏宝阁链接，已退出。")

    if args.install_playwright:
        install_playwright()

    ensure_playwright_available()
    result = crawl_yzg_status(
        url,
        headed=args.headed,
        wait_ms=args.wait_ms,
        timeout_ms=args.timeout_ms,
    )
    print_result(result, args.out)


def ensure_playwright_available() -> None:
    try:
        import playwright  # noqa: F401
    except ImportError as exc:
        raise SystemExit(
            "缺少 Playwright，请先运行：\n"
            "  python -m pip install playwright\n"
            "  python -m playwright install chromium\n"
            "也可以直接运行：\n"
            "  python standalone_yzg_crawler.py --install-playwright"
        ) from exc


def configure_stdio() -> None:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass


def crawl_yzg_status(
    url: str,
    *,
    headed: bool = False,
    wait_ms: int = 8000,
    timeout_ms: int = 60000,
) -> dict[str, Any]:
    from playwright.sync_api import sync_playwright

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
        try:
            page.wait_for_load_state("networkidle", timeout=10000)
        except Exception:
            pass
        initial_kv_lists = page.evaluate(CAPTURE_KV_LISTS_JS)
        click_asset_tab(page)

        result = page.evaluate(CAPTURE_YZG_JS)
        asset_kv_lists = page.evaluate(CAPTURE_KV_LISTS_JS)
        result["kvLists"] = merge_kv_results(initial_kv_lists, asset_kv_lists)
        browser.close()
        return result


def print_result(result: dict[str, Any], out_path: str | None = None) -> None:
    output = json.dumps(result, ensure_ascii=False, indent=2)
    if out_path:
        Path(out_path).write_text(output + "\n", encoding="utf-8")
        print(f"已保存曜之阁结果: {out_path}")
    print(output)


def merge_kv_results(*results: dict[str, Any]) -> dict[str, Any]:
    lists: list[dict[str, Any]] = []
    seen_lists: set[str] = set()
    seen_items: set[str] = set()
    items: list[dict[str, Any]] = []

    for result in results:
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
                items.append({**item, "title": kv_list.get("title", "")})

    return {
        "count": len(lists),
        "itemCount": len(items),
        "lists": lists,
        "items": items,
    }


def click_asset_tab(page: Any) -> None:
    try:
        page.evaluate(CLICK_ASSET_TAB_JS)
        page.wait_for_timeout(3000)
        try:
            page.wait_for_selector(".product-content.content-asset, .yzg-status, yzg-status", timeout=15000)
        except Exception:
            pass
        try:
            page.wait_for_load_state("networkidle", timeout=10000)
        except Exception:
            pass
    except Exception:
        pass


def install_playwright() -> None:
    subprocess.check_call([sys.executable, "-m", "pip", "install", "playwright"])
    subprocess.check_call([sys.executable, "-m", "playwright", "install", "chromium"])


if __name__ == "__main__":
    main()
