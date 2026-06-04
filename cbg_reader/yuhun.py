from __future__ import annotations

from collections import Counter
from functools import lru_cache
from typing import Any

from .analysis.yuhun.damage import pve_data_metrics
from .analysis.yuhun.items import analyze_item, as_int, equipped_by_uuid
from .analysis.yuhun.speed import build_speed_client_model, build_speed_tiers, speed_landmarks, speed_metrics, speed_tiers
from .game_config import load_game_config, parse_game_config_js


@lru_cache(maxsize=1)
def load_yuhun_suits() -> dict[int, dict[str, Any]]:
    config = load_game_config()
    return {
        int(entry[0]): {
            "id": int(entry[0]),
            "name": entry[1],
            "pinyin": entry[2],
            "two_piece_effect": entry[3],
            "four_piece_effect": entry[4],
        }
        for entry in config.get("yuhun_list") or []
        if isinstance(entry, list) and len(entry) >= 5
    }


def analyze_yuhun(
    equip_data: Any,
    suits: dict[int, dict[str, Any]] | None = None,
    include_suit_speed_tiers: bool = True,
    include_constraint_speed_tiers: bool = True,
    include_pve_data: bool = False,
) -> dict[str, Any]:
    if not isinstance(equip_data, dict):
        return {"summary": {}, "items": []}
    warning = None
    if suits is None:
        try:
            suits = load_yuhun_suits()
        except Exception as exc:
            suits = {}
            warning = f"\u65e0\u6cd5\u8bfb\u53d6\u5fa1\u9b42\u5957\u88c5\u5b57\u5178\uff1a{exc}"
    inventory = equip_data.get("inventory") if isinstance(equip_data.get("inventory"), dict) else {}
    boss_equips = set(equip_data.get("boss_equips") or [])
    equipped = equipped_by_uuid(equip_data.get("heroes"))
    items = [
        analyze_item(uuid, raw, boss_equips, equipped, suits)
        for uuid, raw in inventory.items()
        if isinstance(raw, dict)
    ]
    items.sort(key=lambda item: (item["position"], -item["stars"], -item["level"], item["suit_id"], item["uuid"]))
    summary = {
        "total_owned": as_int(equip_data.get("equips_summary")),
        "public_detail_count": len(items),
        "hidden_by_public_page_count": max(0, as_int(equip_data.get("equips_summary")) - len(items)),
        "level_15_count": as_int(equip_data.get("level_15")),
        "equipped_count": sum(item["is_equipped"] for item in items),
        "boss_count": sum(item["is_boss"] for item in items),
        "position_counts": _counter(item["position_name"] for item in items),
        "suit_counts": _counter(item["name"] for item in items),
        "attribute_occurrences": _counter(attribute["name"] for item in items for attribute in item["attributes"]),
    }
    landmarks = speed_landmarks(items)
    result = {
        "summary": summary,
        "speed_metrics": speed_metrics(items, landmarks),
        "landmarks": landmarks,
        "speed_tiers": speed_tiers(
            items,
            include_suits=include_suit_speed_tiers,
            include_constraints=include_constraint_speed_tiers,
        ),
        "items": items,
    }
    if include_pve_data:
        result["pve_data"] = pve_data_metrics(items)
    warnings = [warning] if warning else []
    obfuscated = sum(item["has_obfuscated_attributes"] for item in items)
    if obfuscated:
        warnings.append(f"{obfuscated} \u6761\u516c\u5f00\u5fa1\u9b42\u5c5e\u6027\u542b\u5360\u4f4d\u7b26\uff0c\u5df2\u6062\u590d\u53ef\u786e\u5b9a\u5b57\u6bb5")
    if warnings:
        result["warnings"] = warnings
    return result


def _counter(values) -> dict[str, int]:
    return dict(Counter(values).most_common())


__all__ = [
    "analyze_yuhun",
    "build_speed_client_model",
    "build_speed_tiers",
    "load_yuhun_suits",
    "parse_game_config_js",
]
