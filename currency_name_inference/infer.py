from __future__ import annotations

import json
import re
from collections import defaultdict
from decimal import Decimal, InvalidOperation
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Iterable

MAX_LABEL_LENGTH = 30
ASSET_ITEM_KEY_RE = re.compile(r"\b(?:icon-asset|icon-buff)-([A-Za-z0-9_-]+)\b")
ASSET_IMAGE_ID_RES = (
    (re.compile(r"/currency/(\d+)\.png(?:\?|$)"), "currency"),
    (re.compile(r"/jjcard/(\d+)\.png(?:\?|$)"), "lbscards"),
    (re.compile(r"/yaozhige/([^/.]+)\.png(?:\?|$)"), "yaozhige"),
)
LABEL_AMOUNT_RE = re.compile(
    r"(?P<label>[\u4e00-\u9fffA-Za-z0-9\u00b7\u30fb\uff08\uff09()"
    r"\u300a\u300b\u3010\u3011\[\]_\-/]{1,30})"
    r"\s*(?:[:\uff1aXx\u00d7*]\s*)?"
    r"(?P<count>\d{1,12})(?:\s*[\u4e2a\u5f20\u679a\u9879])?$"
)
PURE_NUMBER_RE = re.compile(r"\d{1,12}")
CURRENCY_KEY_RE = re.compile(r"^currency_\d+$")
EXCLUDED_JSON_PATH_PARTS = (
    "inventory",
    "equips",
    "boss_equips",
    "yuhun",
    "speed_model",
    "speed_tiers",
)

LABEL_BLOCKLIST = (
    "SSR",
    "SP",
    "UR",
    "一速",
    "二速",
    "三速",
    "价格",
    "账号",
    "商品",
    "编号",
    "签到",
    "等级",
    "式神",
    "御魂",
    "皮肤",
    "图鉴",
    "总数",
    "数量",
    "满技能",
    "六星",
    "公示",
    "还价",
    "降价",
)


class _TextNodeParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.stack: list[dict[str, Any]] = []
        self.nodes: list[dict[str, Any]] = []
        self.li_items: list[dict[str, Any]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attributes = {key.lower(): value or "" for key, value in attrs}
        frame = {"tag": tag.lower(), "attrs": attributes, "text_parts": []}
        self.stack.append(frame)

    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()
        while self.stack:
            current = self.stack.pop()
            text = _clean_text(" ".join(current.get("text_parts") or []))
            if self.stack and text:
                self.stack[-1]["text_parts"].append(text)
            if current["tag"] == "li" and text:
                self.li_items.append(
                    {
                        "id": current.get("attrs", {}).get("id"),
                        "class": current.get("attrs", {}).get("class"),
                        "path": "/".join(frame["tag"] for frame in [*self.stack, current]),
                        "text": text,
                    }
                )
            if current["tag"] == tag:
                break

    def handle_data(self, data: str) -> None:
        if self.stack and self.stack[-1]["tag"] in {"script", "style", "noscript", "template", "svg", "canvas"}:
            return
        text = _clean_text(data)
        if not text:
            return
        if self.stack:
            self.stack[-1]["text_parts"].append(text)
        self.nodes.append({"path": "/".join(frame["tag"] for frame in self.stack), "text": text})


class _AssetItemParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.stack: list[dict[str, Any]] = []
        self.items: list[dict[str, Any]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attributes = {key.lower(): value or "" for key, value in attrs}
        class_name = attributes.get("class", "")
        frame = {
            "tag": tag.lower(),
            "attrs": attributes,
            "text_parts": [],
            "span_role": _span_role(tag, class_name),
            "names": [],
            "values": [],
            "keys": [],
        }
        self.stack.append(frame)
        self._add_key_from_class(class_name)
        if tag.lower() == "img":
            self._add_key_from_src(attributes.get("src", ""))

    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()
        while self.stack:
            current = self.stack.pop()
            text = _clean_text(" ".join(current.get("text_parts") or []))
            if current.get("span_role") and text:
                self._add_span_text(current["span_role"], text)
            if current["tag"] in {"li", "div"} and current.get("names"):
                item = _asset_item_from_frame(current)
                if item:
                    self.items.append(item)
            if self.stack and text:
                self.stack[-1]["text_parts"].append(text)
            if current["tag"] == tag:
                break

    def handle_data(self, data: str) -> None:
        text = _clean_text(data)
        if text and self.stack:
            self.stack[-1]["text_parts"].append(text)

    def _add_span_text(self, role: str, text: str) -> None:
        for frame in reversed(self.stack):
            if frame["tag"] in {"li", "div"}:
                frame["names" if role == "name" else "values"].append(text)
                return

    def _add_key_from_class(self, class_name: str) -> None:
        match = ASSET_ITEM_KEY_RE.search(class_name or "")
        if not match:
            return
        key = _asset_key_from_icon_suffix(match.group(1), class_name)
        if key:
            self._add_key_to_current_item(key)

    def _add_key_from_src(self, src: str) -> None:
        key = _asset_key_from_image_src(src)
        if key:
            self._add_key_to_current_item(key)

    def _add_key_to_current_item(self, key: str) -> None:
        for frame in reversed(self.stack):
            if frame["tag"] in {"li", "div"}:
                frame["keys"].append(key)
                return


def collect_html_text_nodes(html: str) -> list[dict[str, Any]]:
    parser = _TextNodeParser()
    parser.feed(html)
    return _dedupe_nodes(parser.nodes)


def collect_html_li_items(html: str) -> list[dict[str, Any]]:
    parser = _TextNodeParser()
    parser.feed(html)
    return _dedupe_li_items(parser.li_items)


def collect_asset_dom_items(html: str) -> list[dict[str, Any]]:
    parser = _AssetItemParser()
    parser.feed(html)
    return _dedupe_asset_dom_items(parser.items)


def load_detail_payload(path: str | Path) -> dict[str, Any]:
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    return normalize_detail_payload(payload)


def normalize_detail_payload(payload: Any) -> dict[str, Any]:
    if isinstance(payload, dict) and isinstance(payload.get("equip_desc"), str):
        nested = json.loads(payload["equip_desc"])
        return nested if isinstance(nested, dict) else {}
    return payload if isinstance(payload, dict) else {}


def infer_currency_names(html: str, detail_payload: dict[str, Any]) -> dict[str, Any]:
    general_result = infer_rendered_json_labels(html, detail_payload)
    confirmed_labels = {
        key: value
        for key, value in general_result["confirmed_labels"].items()
        if CURRENCY_KEY_RE.fullmatch(key)
    }
    return {
        **general_result,
        "schema_version": "currency-name-inference-v1",
        "confirmed_labels": confirmed_labels,
        "python_mapping": _python_mapping(confirmed_labels),
    }


def extract_asset_content_items(asset_content: dict[str, Any]) -> dict[str, Any]:
    modules = []
    flat_items = []
    for module_index, module in enumerate(asset_content.get("modules") or [], start=1):
        title = _clean_text(str(module.get("title") or f"module {module_index}"))
        html = str(module.get("html") or "")
        items = collect_asset_dom_items(html)
        for item_index, item in enumerate(items, start=1):
            item["module"] = title
            item["module_index"] = module_index
            item["order"] = item_index
            flat_items.append(item)
        modules.append({"title": title, "item_count": len(items), "items": items})
    return {
        "schema_version": "asset-content-dom-v1",
        "found": bool(asset_content.get("found")),
        "module_count": len(modules),
        "item_count": len(flat_items),
        "modules": modules,
        "items": flat_items,
    }


def infer_rendered_json_labels(html: str, detail_payload: dict[str, Any]) -> dict[str, Any]:
    nodes = collect_html_text_nodes(html)
    li_items = collect_html_li_items(html)
    amount_candidates = extract_labeled_amounts(nodes)
    json_values = extract_non_yuhun_numeric_values(detail_payload)
    json_by_key = {item["key"]: item for item in json_values}
    confirmed: dict[str, dict[str, Any]] = {}
    structured_matches = infer_from_li_ids(li_items, json_by_key)
    confirmed.update(structured_matches)

    labels_by_count: dict[int, dict[str, dict[str, Any]]] = defaultdict(dict)
    for amount in amount_candidates:
        labels_by_count[amount["count"]].setdefault(_normalize_label(amount["label"]), amount)

    json_by_count: dict[int, list[dict[str, Any]]] = defaultdict(list)
    for item in json_values:
        json_by_count[item["count"]].append(item)

    ambiguous: list[dict[str, Any]] = []
    unmatched: list[dict[str, Any]] = []
    for count, json_items in sorted(json_by_count.items()):
        json_items = [item for item in json_items if item["key"] not in confirmed]
        if not json_items:
            continue
        candidates = list(labels_by_count.get(count, {}).values())
        if len(json_items) == 1 and len(candidates) == 1:
            item = json_items[0]
            confirmed[item["key"]] = {
                "label": candidates[0]["label"],
                "count": count,
                "json_path": item["path"],
                "html_node_text": candidates[0]["node_text"],
                "html_node_path": candidates[0].get("node_path"),
                "confidence": "unique_count",
            }
        elif candidates:
            ambiguous.append(
                {
                    "count": count,
                    "json_values": json_items,
                    "candidates": candidates,
                }
            )
        else:
            unmatched.extend(json_items)

    return {
        "schema_version": "rendered-json-name-inference-v1",
        "confirmed_labels": confirmed,
        "ambiguous_matches": ambiguous,
        "unmatched_json_values": unmatched,
        "amount_candidate_count": len(amount_candidates),
        "li_item_count": len(li_items),
        "json_value_count": len(json_values),
        "python_mapping": _python_mapping(confirmed),
    }


def infer_from_li_ids(
    li_items: list[dict[str, Any]],
    json_by_key: dict[str, dict[str, Any]],
) -> dict[str, dict[str, Any]]:
    confirmed: dict[str, dict[str, Any]] = {}
    for item in li_items:
        raw_id = str(item.get("id") or "").strip()
        key = _li_id_to_json_key(raw_id, json_by_key)
        if not key:
            continue
        label, count = _label_count_from_li_text(str(item.get("text") or ""))
        if not label:
            continue
        json_item = json_by_key[key]
        confidence = "li_id"
        if count is not None:
            if count != json_item["count"]:
                continue
            confidence = "li_id_and_count"
        confirmed[key] = {
            "label": label,
            "count": json_item["count"],
            "json_path": json_item["path"],
            "html_node_text": item.get("text"),
            "html_node_path": item.get("path"),
            "html_id": raw_id,
            "confidence": confidence,
        }
    return confirmed


def extract_currency_values(payload: dict[str, Any]) -> list[dict[str, Any]]:
    return [
        item
        for item in extract_non_yuhun_numeric_values(payload)
        if CURRENCY_KEY_RE.fullmatch(item["key"])
    ]


def extract_non_yuhun_numeric_values(payload: dict[str, Any]) -> list[dict[str, Any]]:
    result: list[dict[str, Any]] = []
    seen: set[tuple[str, int, str]] = set()

    def walk(value: Any, path: str) -> None:
        if _is_excluded_json_path(path):
            return
        if isinstance(value, dict):
            for key, child in value.items():
                child_path = f"{path}.{key}" if path else str(key)
                if _is_int_like(child):
                    count = _as_int(child)
                    entry_key = (_json_key(str(key), child_path), count, child_path)
                    if count > 0 and entry_key not in seen:
                        seen.add(entry_key)
                        result.append({"key": entry_key[0], "count": count, "path": child_path})
                walk(child, child_path)
        elif isinstance(value, list):
            for index, child in enumerate(value):
                walk(child, f"{path}[{index}]")

    walk(payload, "")
    result.sort(key=lambda item: (item["key"], item["path"]))
    return result


def extract_labeled_amounts(nodes: list[dict[str, Any]]) -> list[dict[str, Any]]:
    result: list[dict[str, Any]] = []
    seen: set[tuple[str, int, str]] = set()
    for index, node in enumerate(nodes):
        text = str(node.get("text") or "").strip()
        _add_amount(result, seen, _amount_from_text(text, node, "same_node"))
        if index + 1 >= len(nodes):
            continue
        next_text = str(nodes[index + 1].get("text") or "").strip()
        if not PURE_NUMBER_RE.fullmatch(next_text):
            continue
        label = _clean_label(text)
        if not _is_likely_asset_label(label):
            continue
        _add_amount(
            result,
            seen,
            {
                "label": label,
                "count": _as_int(next_text),
                "source": "adjacent_nodes",
                "node_text": f"{text} {next_text}",
                "node_path": node.get("path"),
            },
        )
    return result


def _amount_from_text(text: str, node: dict[str, Any], source: str) -> dict[str, Any] | None:
    match = LABEL_AMOUNT_RE.search(text)
    if not match:
        return None
    label = _clean_label(match.group("label"))
    count = _as_int(match.group("count"))
    if count <= 0 or not _is_likely_asset_label(label):
        return None
    return {
        "label": label,
        "count": count,
        "source": source,
        "node_text": text,
        "node_path": node.get("path"),
    }


def _add_amount(
    result: list[dict[str, Any]],
    seen: set[tuple[str, int, str]],
    amount: dict[str, Any] | None,
) -> None:
    if not amount:
        return
    key = (_normalize_label(amount["label"]), _as_int(amount["count"]), str(amount.get("source") or ""))
    if key in seen:
        return
    seen.add(key)
    result.append(amount)


def _python_mapping(confirmed: dict[str, dict[str, Any]]) -> str:
    if not confirmed:
        return "KNOWN_CURRENCY_LABELS.update({})"
    lines = ["KNOWN_CURRENCY_LABELS.update({"]
    for key, item in sorted(confirmed.items()):
        lines.append(f'    "{key}": "{item["label"]}",')
    lines.append("})")
    return "\n".join(lines)


def _dedupe_nodes(nodes: Iterable[dict[str, Any]]) -> list[dict[str, Any]]:
    result = []
    seen: set[tuple[str, str]] = set()
    for node in nodes:
        text = _clean_text(str(node.get("text") or ""))
        path = str(node.get("path") or "")
        key = (path, text)
        if not text or key in seen:
            continue
        seen.add(key)
        result.append({"path": path, "text": text})
    return result


def _dedupe_li_items(items: Iterable[dict[str, Any]]) -> list[dict[str, Any]]:
    result = []
    seen: set[tuple[str, str, str]] = set()
    for item in items:
        html_id = str(item.get("id") or "").strip()
        text = _clean_text(str(item.get("text") or ""))
        path = str(item.get("path") or "")
        key = (html_id, path, text)
        if not text or key in seen:
            continue
        seen.add(key)
        result.append({"id": html_id, "class": item.get("class"), "path": path, "text": text})
    return result


def _dedupe_asset_dom_items(items: Iterable[dict[str, Any]]) -> list[dict[str, Any]]:
    result = []
    seen: set[tuple[str, str, str]] = set()
    for item in items:
        label = _clean_text(str(item.get("label") or ""))
        value = _clean_text(str(item.get("value") or ""))
        key = _clean_text(str(item.get("key") or ""))
        dedupe_key = (key, label, value)
        if not label or dedupe_key in seen:
            continue
        seen.add(dedupe_key)
        result.append({**item, "key": key, "label": label, "value": value})
    return result


def _li_id_to_json_key(raw_id: str, json_by_key: dict[str, dict[str, Any]]) -> str | None:
    if not raw_id:
        return None
    candidates = [raw_id]
    if raw_id.isdigit():
        candidates.append(f"currency_{raw_id}")
    if raw_id.startswith("currency-"):
        candidates.append(raw_id.replace("currency-", "currency_", 1))
    if raw_id.startswith("currency_"):
        candidates.append(raw_id)
    for candidate in candidates:
        if candidate in json_by_key:
            return candidate
    return None


def _label_count_from_li_text(text: str) -> tuple[str | None, int | None]:
    cleaned = _clean_text(text)
    if not cleaned:
        return None, None
    match = LABEL_AMOUNT_RE.search(cleaned)
    if match:
        label = _clean_label(match.group("label"))
        if _is_likely_asset_label(label):
            return label, _as_int(match.group("count"))
    tokens = re.findall(r"\d{1,12}", cleaned)
    count = _as_int(tokens[-1]) if tokens else None
    label_text = re.sub(r"\d{1,12}\s*[\u4e2a\u5f20\u679a\u9879]?$", "", cleaned).strip()
    label = _clean_label(label_text)
    if _is_likely_asset_label(label):
        return label, count
    return None, count


def _is_excluded_json_path(path: str) -> bool:
    lowered = path.lower()
    return any(part in lowered for part in EXCLUDED_JSON_PATH_PARTS)


def _json_key(key: str, path: str) -> str:
    if CURRENCY_KEY_RE.fullmatch(key):
        return key
    return path


def _asset_item_from_frame(frame: dict[str, Any]) -> dict[str, Any] | None:
    names = [name for name in frame.get("names") or [] if name]
    if not names:
        return None
    label = _clean_text(str(names[0]))
    values = [value for value in frame.get("values") or [] if value]
    value = _clean_text(str(values[0])) if values else ""
    key = _first_unique(frame.get("keys") or []) or _slug_label(label)
    count = _asset_count_from_display(value)
    return {
        "key": key,
        "label": label,
        "value": value,
        "count": count,
        "source": "asset_dom",
    }


def _span_role(tag: str, class_name: str) -> str | None:
    if tag.lower() != "span":
        return None
    classes = set((class_name or "").split())
    if "name" in classes:
        return "name"
    if "val" in classes:
        return "value"
    return None


def _asset_key_from_icon_suffix(suffix: str, class_name: str) -> str:
    if suffix.isdigit():
        return f"currency_{suffix}"
    if "icon-buff-" in class_name:
        return f"buff.{suffix.replace('-', '_')}"
    return suffix.replace("-", "_")


def _asset_key_from_image_src(src: str) -> str:
    for pattern, prefix in ASSET_IMAGE_ID_RES:
        match = pattern.search(src or "")
        if not match:
            continue
        value = match.group(1).replace("-", "_")
        if prefix == "currency":
            return f"currency_{value}"
        return f"{prefix}.{value}"
    return ""


def _asset_count_from_display(value: str) -> int | None:
    cleaned = _clean_text(value).replace(",", "")
    match = re.fullmatch(r"(\d+(?:\.\d+)?)(万|亿)?", cleaned)
    if not match:
        return None
    try:
        number = Decimal(match.group(1))
    except InvalidOperation:
        return None
    unit = match.group(2)
    if unit == "万":
        number *= Decimal(10000)
    elif unit == "亿":
        number *= Decimal(100000000)
    return int(number)


def _first_unique(values: Iterable[str]) -> str:
    for value in values:
        value = str(value or "").strip()
        if value:
            return value
    return ""


def _slug_label(label: str) -> str:
    return "asset." + re.sub(r"\W+", "_", label, flags=re.UNICODE).strip("_")


def _clean_text(value: str) -> str:
    return re.sub(r"\s+", " ", _repair_mojibake(value)).strip()


def _clean_label(value: str) -> str:
    return re.sub(r"\s+", "", value).strip(" :：,，;；|")[:MAX_LABEL_LENGTH]


def _normalize_label(value: str) -> str:
    return re.sub(r"\s+", "", value).casefold()


def _is_likely_asset_label(label: str) -> bool:
    if not label or len(label) > MAX_LABEL_LENGTH:
        return False
    if not re.search(r"[\u4e00-\u9fff]", label):
        return False
    if PURE_NUMBER_RE.fullmatch(label):
        return False
    if any(token in label for token in LABEL_BLOCKLIST):
        return False
    if label.startswith(("￥", "¥")) or label.endswith(("元", "天")):
        return False
    return True


def _is_int_like(value: Any) -> bool:
    if isinstance(value, bool):
        return False
    if isinstance(value, int):
        return True
    if isinstance(value, str):
        return bool(PURE_NUMBER_RE.fullmatch(value.strip()))
    return False


def _repair_mojibake(value: str) -> str:
    candidates: list[tuple[str, bool]] = [(value, False)]
    for encoding in ("gb18030", "gbk"):
        try:
            candidates.append((value.encode(encoding).decode("utf-8"), True))
        except UnicodeError:
            continue
    return max(candidates, key=lambda item: _text_quality_score(item[0], original=value, repaired=item[1]))[0]


def _text_quality_score(value: str, original: str = "", repaired: bool = False) -> int:
    score = len(re.findall(r"[\u4e00-\u9fff]", value)) * 2
    score -= value.count("\ufffd") * 20
    score -= len(re.findall(r"[\ue000-\uf8ff]", value)) * 8
    score -= len(re.findall(r"[\u0400-\u052f]", value)) * 4
    if repaired and original and len(value) < len(original) and re.search(r"[\u4e00-\u9fff]", value):
        score += (len(original) - len(value)) * 6
    return score


def _as_int(value: Any) -> int:
    try:
        return int(value or 0)
    except (TypeError, ValueError):
        return 0
