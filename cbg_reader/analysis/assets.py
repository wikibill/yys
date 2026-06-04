from __future__ import annotations

import re
from typing import Any, Iterable

from .common import as_int
from .config.assets import ASSET_CATEGORY_LABELS, ASSET_SPECS, BUFF_FIELDS, FIXED_ASSET_KEYS
from .config.currencies import KNOWN_CURRENCY_LABELS


def analyze_assets(
    data: dict[str, Any],
    config: dict[str, Any] | None = None,
) -> dict[str, Any]:
    unknown_currencies = _unknown_currencies(data)
    items = [_field_item(data, *spec) for spec in ASSET_SPECS]
    items.extend(_buff_items(data))
    items.extend(_realm_card_items(data))
    items.extend(_currency_items(unknown_currencies, config or {}))
    totals = [
        {"key": item["key"], "label": item["label"], "count": item["count"]}
        for item in items
        if item["is_summary"]
    ]
    result = {
        "totals": totals,
        "tree": _build_tree(items),
        "categories": _build_categories(items),
        "items": items,
        "draw_power": _draw_power(data),
        "unknown_currencies": unknown_currencies,
        "unknown_currency_count": len(unknown_currencies),
    }
    result.update(
        {
            "goyu": as_int(data.get("goyu")),
            "soul_jade": as_int(data.get("soul_jade")),
            "hunyu": as_int(data.get("hunyu")),
            "money": as_int(data.get("money")),
            "strength": as_int(data.get("strength")),
            "mystery_amulet": as_int(data.get("gameble_card")),
            "ar_amulet": as_int(data.get("ar_gamble_card")),
            "skin_coupon": as_int(data.get("skin_coupon")),
            "medal": as_int(data.get("medal")),
            "honor_score": as_int(data.get("honor_score")),
            "redheart": as_int(data.get("redheart")),
            "currencies": data.get("cbg_currency_list") or {},
            "buffs": {key: data.get(key) or {} for key in BUFF_FIELDS},
            "realm_cards": _realm_card_summary(data),
        }
    )
    return result


def _draw_power(data: dict[str, Any]) -> dict[str, int]:
    goyu_draws = as_int(data.get("goyu")) // 100
    mystery_amulet = as_int(data.get("gameble_card"))
    ar_amulet = as_int(data.get("ar_gamble_card"))
    return {
        "goyu_draws": goyu_draws,
        "mystery_amulet": mystery_amulet,
        "ar_amulet": ar_amulet,
        "total": goyu_draws + mystery_amulet + ar_amulet,
    }


def _field_item(
    data: dict[str, Any],
    key: str,
    label: str,
    path: tuple[str, ...],
    summary: bool,
    order: int,
) -> dict[str, Any]:
    return _item(key, label, as_int(data.get(key)), path, summary, order, "field")


def _unknown_currencies(data: dict[str, Any]) -> dict[str, int]:
    currencies = data.get("cbg_currency_list")
    currencies = currencies if isinstance(currencies, dict) else {}
    merged = {str(key): value for key, value in currencies.items()}
    for key, value in data.items():
        if str(key).startswith("currency_") and key not in merged:
            merged[str(key)] = value
    return {key: as_int(value) for key, value in sorted(merged.items())}


def _currency_items(
    currencies: dict[str, int],
    config: dict[str, Any],
) -> list[dict[str, Any]]:
    items = []
    for order, (key, count) in enumerate(currencies.items(), start=1):
        if key in FIXED_ASSET_KEYS:
            continue
        label, category_label, label_source = _currency_label(key, config)
        item = (
            _item(
                key,
                label,
                count,
                (category_label, label),
                False,
                3000 + order,
                "currency",
            )
        )
        item["label_source"] = label_source
        items.append(item)
    return items


def _currency_label(
    key: str,
    config: dict[str, Any],
) -> tuple[str, str, str]:
    currency_id = key.removeprefix("currency_")
    for config_key in ("cbg_special_skin_list", "cbg_special_skin_list_2"):
        values = config.get(config_key)
        if isinstance(values, dict):
            name = values.get(currency_id)
            if isinstance(name, str) and name.strip():
                return name.strip(), ASSET_CATEGORY_LABELS["skin_tools"], "official_config"
    known_label = KNOWN_CURRENCY_LABELS.get(key) or KNOWN_CURRENCY_LABELS.get(currency_id)
    if known_label:
        return known_label, ASSET_CATEGORY_LABELS["misc_assets"], "known_currency"
    return f"其余资产 {currency_id}", ASSET_CATEGORY_LABELS["misc_assets"], "fallback"


def _realm_card_items(data: dict[str, Any]) -> list[dict[str, Any]]:
    summary = _realm_card_summary(data)
    if not summary["total"]:
        return []
    items = [
        _item(
            "lbscards.six_star_total",
            "六星结界卡总数",
            summary["total"],
            (ASSET_CATEGORY_LABELS["realm_cards"], "总数"),
            True,
            500,
            "realm_card",
        )
    ]
    for index, card in enumerate(summary["items"], start=1):
        items.append(
            _item(
                f"lbscards.{card['id']}",
                f"六星{card['name']}",
                card["count"],
                (ASSET_CATEGORY_LABELS["realm_cards"], card["name"]),
                False,
                500 + index,
                "realm_card",
            )
        )
    return items


def _realm_card_summary(data: dict[str, Any]) -> dict[str, Any]:
    raw = data.get("lbscards")
    if not isinstance(raw, dict):
        return {"total": 0, "items": []}
    items = []
    for card_id, value in raw.items():
        if not isinstance(value, dict) or as_int(value.get("star")) != 6:
            continue
        count = as_int(value.get("num"))
        if count <= 0:
            continue
        items.append(
            {
                "id": str(card_id),
                "name": str(value.get("name") or card_id),
                "count": count,
            }
        )
    items.sort(key=lambda item: (-item["count"], item["name"]))
    return {"total": sum(item["count"] for item in items), "items": items}


def _buff_items(data: dict[str, Any]) -> list[dict[str, Any]]:
    items = []
    for field, label in BUFF_FIELDS.items():
        value = data.get(field)
        if isinstance(value, dict):
            for key, child in sorted(value.items()):
                items.append(
                    _item(
                        f"{field}.{key}",
                        f"{label} {_buff_key_label(key)}",
                        as_int(child),
                        ("加成时间", label, str(key)),
                        False,
                        2000,
                        "buff",
                        value=_duration_text(as_int(child)),
                    )
                )
        elif value not in (None, ""):
            count = as_int(value)
            items.append(_item(field, label, count, ("加成时间", label, label), False, 2000, "buff", value=_duration_text(count)))
    return items


def _item(
    key: str,
    label: str,
    count: int,
    path: tuple[str, ...],
    summary: bool,
    order: int,
    source: str,
    value: Any = None,
) -> dict[str, Any]:
    item = {
        "key": key,
        "label": label,
        "count": count,
        "path": list(path),
        "is_summary": summary,
        "order": order,
        "source": source,
    }
    if value is not None:
        item["value"] = value
    return item


def _buff_key_label(value: Any) -> str:
    text = str(value)
    match = re.fullmatch(r"(\d+)_percent", text)
    if match:
        return f"{match.group(1)}%"
    return text


def _duration_text(seconds: int) -> str:
    if seconds <= 0:
        return "0"
    days, remainder = divmod(seconds, 86_400)
    hours, remainder = divmod(remainder, 3_600)
    minutes, _seconds = divmod(remainder, 60)
    if days:
        return f"{days}天{hours}小时"
    if hours:
        return f"{hours}小时{minutes}分"
    if minutes:
        return f"{minutes}分钟"
    return f"{seconds}秒"


def _build_tree(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    root: dict[str, Any] = {}
    for item in items:
        cursor = root
        for depth, name in enumerate(item["path"]):
            cursor = cursor.setdefault(name, {"name": name, "depth": depth, "children": {}, "items": []})
            cursor["items"].append(item)
            cursor = cursor["children"]
    return [_serialize_node(node) for node in root.values()]


def _build_categories(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    result = []
    for key, label in ASSET_CATEGORY_LABELS.items():
        category_items = [
            item
            for item in items
            if _category_key(item) == key and (item["count"] or item["is_summary"] or item["source"] == "buff")
        ]
        category_items.sort(key=lambda item: (item["order"], item["label"]))
        result.append(
            {
                "key": key,
                "label": label,
                "items": category_items,
                "item_count": len(category_items),
                "non_zero_count": sum(item["count"] != 0 for item in category_items),
            }
        )
    return result


def _category_key(item: dict[str, Any]) -> str | None:
    first_path = (item.get("path") or [None])[0]
    for key, label in ASSET_CATEGORY_LABELS.items():
        if first_path == label:
            return key
    return None


def _serialize_node(node: dict[str, Any]) -> dict[str, Any]:
    direct_items = [item for item in node["items"] if item["path"][-1] == node["name"]]
    unique_items = {item["key"]: item for item in node["items"]}
    return {
        "name": node["name"],
        "depth": node["depth"],
        "item_count": len(unique_items),
        "non_zero_item_count": sum(item["count"] != 0 for item in unique_items.values()),
        "children": [_serialize_node(child) for child in node["children"].values()],
        "items": direct_items,
    }


TEXT_ASSET_RULES = (
    ("yaozhige", "yaozhige_open", "曜之阁", (r"曜之阁(?:已)?开启", r"开启曜之阁"), "已开启"),
    ("realm_cards", "six_star_realm_card", "六星结界卡", (r"六星结界卡[：:x×* ]*(\d+)",), None),
    ("buffs", "yuhun_buff_text", "御魂加成", (r"御魂加成(?:时间)?[：: ]*([\d.]+)\s*(小时|分钟|天)?",), None),
    ("buffs", "awake_buff_text", "觉醒加成", (r"觉醒加成(?:时间)?[：: ]*([\d.]+)\s*(小时|分钟|天)?",), None),
    ("buffs", "gold_buff_text", "金币加成", (r"金币加成(?:时间)?[：: ]*([\d.]+)\s*(小时|分钟|天)?",), None),
    ("buffs", "exp_buff_text", "经验加成", (r"经验加成(?:时间)?[：: ]*([\d.]+)\s*(小时|分钟|天)?",), None),
)


def text_asset_items(values: Iterable[Any]) -> list[dict[str, Any]]:
    text = " ".join(_flatten_text(values))
    if not text:
        return []
    items: list[dict[str, Any]] = []
    seen: set[str] = set()
    for category, key, label, patterns, fixed_value in TEXT_ASSET_RULES:
        for pattern in patterns:
            match = re.search(pattern, text)
            if not match:
                continue
            item_key = f"listing_text.{key}"
            if item_key in seen:
                break
            count = 1
            value_text = fixed_value
            if match.groups():
                count = _number_from_match(match.group(1))
                unit = match.group(2) if len(match.groups()) >= 2 else ""
                value_text = f"{match.group(1)}{unit or ''}"
            items.append(
                {
                    "key": item_key,
                    "label": label,
                    "count": count,
                    "value": value_text or count,
                    "source": "listing_text",
                    "category": category,
                }
            )
            seen.add(item_key)
            break
    return items


def _flatten_text(values: Iterable[Any]) -> list[str]:
    result: list[str] = []
    for value in values:
        if isinstance(value, str):
            result.append(value)
        elif isinstance(value, dict):
            result.extend(_flatten_text(value.values()))
        elif isinstance(value, (list, tuple, set)):
            result.extend(_flatten_text(value))
    return result


def _number_from_match(value: str) -> int:
    try:
        return int(float(value))
    except (TypeError, ValueError):
        return 1
