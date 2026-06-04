from __future__ import annotations

from typing import Any

from .assets import text_asset_items
from .yuhun import present_yuhun


def present_report(
    summary: dict[str, Any],
    role: dict[str, Any],
    yuhun: dict[str, Any],
) -> dict[str, Any]:
    overview = _present_overview(summary, role.get("overview") or {})
    heroes = role.get("heroes") or {}
    skins = role.get("skins") or {}
    shikigami_skin = skins.get("shikigami_skin") or {}
    hunlings = role.get("hunlings") or {}
    frames = role.get("frames") or {}
    honors = role.get("honors") or {}
    yinyangshu = role.get("yinyangshu") or {}
    return {
        "schema_version": "0.4.0",
        "overview": overview,
        "assets": _present_assets(role.get("assets") or {}, summary),
        "heroes": {
            "unit_count": heroes.get("unit_count", 0),
            "unique_owned_count": heroes.get("unique_owned_count", 0),
            "full_skill_unit_count": heroes.get("full_skill_unit_count", 0),
            "six_star_unit_count": heroes.get("six_star_unit_count", 0),
            "uncollected_ticket_count": heroes.get("uncollected_ticket_count", 0),
            "by_rarity": heroes.get("by_rarity") or {},
            "gallery": heroes.get("gallery") or {},
            "missing_count": heroes.get("missing_gallery_count", 0),
            "synthesizable_missing_count": heroes.get("synthesizable_missing_count", 0),
            "missing_items": heroes.get("missing_gallery") or [],
            "damo": heroes.get("damo") or {},
            "yuxing_damo_count": heroes.get("yuxing_damo_count", 0),
        },
        "skins": {
            "owned_count": shikigami_skin.get("official_owned_count", 0),
            "comparable_owned_count": shikigami_skin.get("owned_count", 0),
            "catalog_count": shikigami_skin.get("catalog_count", 0),
            "missing_count": shikigami_skin.get("missing_count", 0),
            "complete": shikigami_skin.get("complete", False),
            "collection_skin_count": skins.get("collection_skin_count", 0),
            "fengzidu": skins.get("fengzidu", 0),
            "categories": [_present_skin_category(item) for item in skins.get("categories") or []],
            "special_skin_cards": skins.get("special_skin_cards") or [],
        },
        "hunlings": {
            "count": hunlings.get("count", 0),
            "six_star_count": hunlings.get("six_star_count", 0),
            "level_20_count": hunlings.get("level_20_count", 0),
            "shiny_count": hunlings.get("shiny_count", 0),
            "by_onmyoji": hunlings.get("by_onmyoji") or {},
            "items": hunlings.get("items") or [],
        },
        "frames": {
            "owned_count": frames.get("owned_count", 0),
            "valuable": frames.get("valuable") or [],
        },
        "honors": {
            "count": honors.get("count", 0),
            "valuable_count": honors.get("valuable_count", 0),
            "valuable": honors.get("valuable") or [],
        },
        "yinyangshu": {
            "available": yinyangshu.get("available", False),
            "owned_count": yinyangshu.get("owned_count", 0),
            "onmyoji_count": yinyangshu.get("onmyoji_count", 0),
            "max_level_count": yinyangshu.get("max_level_count", 0),
            "average_skill_level": yinyangshu.get("average_skill_level"),
            "complete": yinyangshu.get("complete", False),
            "catalog_available": yinyangshu.get("catalog_available", False),
            "detailed_progression_available": yinyangshu.get("detailed_progression_available", False),
            "display_mode": yinyangshu.get("display_mode") or "owned",
            "display_items": yinyangshu.get("display_items") or [],
            "remaining_count": yinyangshu.get("remaining_count", 0),
            "items": yinyangshu.get("items") or [],
            "theme_owned_count": yinyangshu.get("theme_owned_count", 0),
        },
        "yuhun": present_yuhun(yuhun),
        "pve": yuhun.get("pve_data"),
        "speed_model": yuhun.get("speed_model"),
        "ai_hints": {
            "available_questions": [
                "账号整体价值判断",
                "平均输出面板",
                "一速与速度梯队",
                "式神图鉴缺口",
                "资产与抽卡能力",
                "阴阳术和契灵养成",
            ],
            "public_data_only": True,
        },
        "ui_hints": {
            "speed_tiers_computed_locally": True,
            "public_data_only": True,
        },
    }


def _present_listing(summary: dict[str, Any]) -> dict[str, Any]:
    return dict(summary)


def _present_overview(summary: dict[str, Any], overview: dict[str, Any]) -> dict[str, Any]:
    return {
        **overview,
        "name": overview.get("name") or summary.get("name"),
        "level": overview.get("level") or summary.get("level"),
        "origin_server_name": overview.get("origin_server_name") or summary.get("origin_server_name"),
        "sign_days": overview.get("sign_days") or summary.get("sign_days"),
        "listing": _present_listing(summary),
    }


def _present_assets(assets: dict[str, Any], summary: dict[str, Any] | None = None) -> dict[str, Any]:
    items = []
    for item in assets.get("items") or []:
        if item.get("source") != "field":
            continue
        if not item.get("is_summary") and not item.get("count"):
            continue
        items.append(
            {
                "key": item.get("key"),
                "label": item.get("label") or item.get("key"),
                "count": item.get("count", 0),
                "_order": item.get("order", 9999),
            }
        )
    items.sort(key=lambda item: (item["_order"], item["label"]))
    for item in items:
        item.pop("_order", None)
    return {
        "items": items,
        "categories": _present_asset_categories(assets, summary or {}),
        "draw_power": assets.get("draw_power") or {},
    }


def _present_asset_categories(assets: dict[str, Any], summary: dict[str, Any]) -> list[dict[str, Any]]:
    categories = []
    text_items = text_asset_items(
        [
            summary.get("basic_attrs") or [],
            summary.get("highlights") or [],
            summary.get("description") or "",
            [
                node.get("text")
                for node in ((summary.get("page_text_context") or {}).get("nodes") or [])
                if isinstance(node, dict)
            ],
        ]
    )
    text_by_category: dict[str, list[dict[str, Any]]] = {}
    for item in text_items:
        text_by_category.setdefault(str(item.get("category")), []).append(item)

    for category in assets.get("categories") or []:
        key = str(category.get("key") or "")
        display_items = [
            _present_asset_item(item)
            for item in category.get("items") or []
            if _is_presentable_asset_item(item)
        ]
        display_items.extend(_present_asset_item(item) for item in text_by_category.pop(key, []))
        display_items = _dedupe_asset_items(display_items)
        categories.append(
            {
                "key": key,
                "label": category.get("label") or key,
                "items": display_items,
                "item_count": len(display_items),
                "non_zero_count": sum((item.get("count") or 0) != 0 for item in display_items),
            }
        )
    for key, extra_items in text_by_category.items():
        display_items = [_present_asset_item(item) for item in extra_items]
        categories.append(
            {
                "key": key,
                "label": key,
                "items": display_items,
                "item_count": len(display_items),
                "non_zero_count": len(display_items),
            }
        )
    return categories


def _present_asset_item(item: dict[str, Any]) -> dict[str, Any]:
    return {
        "key": item.get("key"),
        "label": item.get("label") or item.get("key"),
        "count": item.get("count", 0),
        "value": item.get("value", item.get("count", 0)),
        "source": item.get("source"),
    }


def _is_presentable_asset_item(item: dict[str, Any]) -> bool:
    label = str(item.get("label") or item.get("key") or "")
    if _is_fallback_asset_label(label):
        return False
    return True


def _is_fallback_asset_label(label: str) -> bool:
    compact = label.strip().replace("_", " ").replace("-", " ")
    parts = compact.split()
    return len(parts) == 2 and parts[0] == "其余资产" and parts[1].isdigit()


def _dedupe_asset_items(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    result = []
    seen = set()
    for item in items:
        key = item.get("key") or item.get("label")
        if key in seen:
            continue
        seen.add(key)
        result.append(item)
    return result


def _present_skin_category(category: dict[str, Any]) -> dict[str, Any]:
    return {
        key: category.get(key)
        for key in (
            "key",
            "label",
            "owned_count",
            "catalog_count",
            "missing_count",
            "complete",
            "display_mode",
            "display_items",
            "remaining_count",
            "owned",
            "missing",
        )
    }
