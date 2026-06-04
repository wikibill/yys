from __future__ import annotations

import argparse
import json
from pathlib import Path

from .infer import extract_asset_content_items, infer_currency_names, load_detail_payload


def main() -> None:
    parser = argparse.ArgumentParser(description="Infer CBG currency ids from rendered HTML labels and JSON counts.")
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--html-file", help="Rendered HTML file to scan.")
    source.add_argument("--rendered-dom-json", help="JSON exported by rendered_dom_capture.js.")
    parser.add_argument("--json-file", help="equip_desc JSON or get_equip_desc response JSON.")
    parser.add_argument("--out", help="Output JSON path. Defaults to stdout.")
    args = parser.parse_args()

    if args.rendered_dom_json:
        rendered = json.loads(Path(args.rendered_dom_json).read_text(encoding="utf-8"))
        asset_content = rendered.get("assetContent") or {}
        html = str(asset_content.get("html") or rendered.get("html") or "")
    else:
        rendered = {}
        asset_content = {}
        html = Path(args.html_file).read_text(encoding="utf-8")
    if args.json_file:
        detail_payload = load_detail_payload(args.json_file)
        result = infer_currency_names(html, detail_payload)
        result["asset_content"] = extract_asset_content_items(asset_content)
    else:
        result = extract_asset_content_items(asset_content)
    output = json.dumps(result, ensure_ascii=False, indent=2)
    if args.out:
        Path(args.out).write_text(output + "\n", encoding="utf-8")
    else:
        print(output)


if __name__ == "__main__":
    main()
