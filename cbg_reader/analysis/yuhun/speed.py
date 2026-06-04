from __future__ import annotations

from collections import Counter
from itertools import combinations
from typing import Any

from .constants import LANDMARK_MIN_SPEED_ROLL_COUNT, LANDMARK_SPECS, RAW_ATTR_ROLL_BASE, SPEED_ATTRIBUTE, SPEED_POSITIONS, SPEED_TIER_COUNT
from .items import as_float, as_int, enhancement_history

SPEED_CLIENT_MODEL_VERSION = "speed-client-model:v2"


def speed_landmarks(items: list[dict[str, Any]]) -> dict[str, Any]:
    result = {}
    for key, name, position, main_attribute, source in LANDMARK_SPECS:
        candidates = [item for item in items if item["is_level_15"] and item["position"] == position and (item.get("main_attribute") or {}).get("name") == main_attribute and sub_attribute_value(item, SPEED_ATTRIBUTE) is not None]
        qualifying = [item for item in candidates if speed_roll_count(item) >= LANDMARK_MIN_SPEED_ROLL_COUNT]
        qualifying.sort(key=lambda item: (-(sub_attribute_value(item, SPEED_ATTRIBUTE) or 0), item["uuid"]))
        result[key] = {
            "name": name, "definition_source": source, "position": position, "main_attribute": main_attribute,
            "min_speed_roll_count": LANDMARK_MIN_SPEED_ROLL_COUNT, "candidate_count": len(candidates),
            "max_secondary_speed": sub_attribute_value(qualifying[0], SPEED_ATTRIBUTE) if qualifying else None,
            "count": len(qualifying), "items": [landmark_item(item) for item in qualifying],
        }
    return result


def speed_metrics(items: list[dict[str, Any]], landmarks: dict[str, Any]) -> dict[str, Any]:
    level_15 = [item for item in items if item["is_level_15"]]
    speed_subs = [item for item in level_15 if sub_attribute_value(item, SPEED_ATTRIBUTE) is not None]
    full_speed = [item for item in speed_subs if speed_roll_count(item) >= LANDMARK_MIN_SPEED_ROLL_COUNT]
    return {
        "definition": "level_15_with_six_speed_rolls", "full_speed_count": len(full_speed),
        "max_secondary_speed": max((sub_attribute_value(item, SPEED_ATTRIBUTE) or 0 for item in speed_subs), default=None),
        "speed_sub_attribute_count": len(speed_subs),
        "speed_sub_attribute_thresholds": {f"gte_{minimum}": sum((sub_attribute_value(item, SPEED_ATTRIBUTE) or 0) >= minimum for item in speed_subs) for minimum in (15, 16, 17, 18)},
        "full_speed_by_position": counter_dict(item["position_name"] for item in full_speed),
        "full_speed_by_suit": counter_dict(item["name"] for item in full_speed),
        "head_count": landmarks["head"]["count"], "tail_count": landmarks["tail"]["count"], "foot_count": landmarks["foot"]["count"],
    }


def speed_tiers(
    items: list[dict[str, Any]],
    tier_count: int = SPEED_TIER_COUNT,
    include_suits: bool = True,
    include_constraints: bool = True,
) -> dict[str, Any]:
    return {
        "scope": "public_yuhun_details", "calculation": "raw_speed_sum_then_round",
        "removal_rule": "remove_previous_lineup_uuids_within_each_category", "tier_count": tier_count,
        "scattered": build_speed_tiers(items, "scattered", tier_count),
        "effect_hit": build_speed_tiers(items, "effect_hit", tier_count) if include_constraints else {"tiers": []},
        "effect_resist": build_speed_tiers(items, "effect_resist", tier_count) if include_constraints else {"tiers": []},
        "suits": {name: build_speed_tiers(items, "suit", tier_count, name) for name in sorted({item["name"] for item in items if item.get("name")})} if include_suits else {},
    }


def build_speed_tiers(items: list[dict[str, Any]], category: str = "scattered", tier_count: int = SPEED_TIER_COUNT, suit_name: str | None = None) -> dict[str, Any]:
    tier_count = max(1, min(int(tier_count), 12))
    if category == "suit" and not suit_name:
        raise ValueError("suit_name is required for suit speed tiers")
    main = {4: "\u6548\u679c\u547d\u4e2d"} if category == "effect_hit" else {4: "\u6548\u679c\u62b5\u6297"} if category == "effect_resist" else None
    values = {item["uuid"]: raw_speed_value(item) for item in items}
    keys = {item["uuid"]: speed_item_sort_key(item, values) for item in items}
    remaining, tiers = list(items), []
    for rank in range(1, tier_count + 1):
        lineup = best_speed_lineup(remaining, suit_name if category == "suit" else None, main, values, keys)
        if lineup is None:
            break
        lineup["rank"] = rank
        tiers.append(lineup)
        removed = set(lineup["removed_uuids"])
        remaining = [item for item in remaining if item["uuid"] not in removed]
    return {"suit": suit_name, "position_main_attributes": main or {}, "tiers": tiers}


def build_speed_client_model(items: list[dict[str, Any]]) -> dict[str, Any]:
    return {
        "model_version": SPEED_CLIENT_MODEL_VERSION,
        "items": [{"uuid": item["uuid"], "name": item["name"], "position": item["position"], "position_name": item["position_name"], "stars": item["stars"], "level": item["level"], "speed": round(raw_speed_value(item), 6), "main_attribute_name": (item.get("main_attribute") or {}).get("name")} for item in items],
        "suits": sorted({item["name"] for item in items if item.get("name")}),
    }


def best_speed_lineup(items, suit_name, position_main_attributes, speed_values, speed_sort_keys):
    position_main_attributes = position_main_attributes or {}
    best, best_suit = {}, {}
    for item in items:
        position = item["position"]
        if position not in SPEED_POSITIONS or (position in position_main_attributes and (item.get("main_attribute") or {}).get("name") != position_main_attributes[position]):
            continue
        if position not in best or speed_sort_keys[item["uuid"]] > speed_sort_keys[best[position]["uuid"]]:
            best[position] = item
        if item["name"] == suit_name and (position not in best_suit or speed_sort_keys[item["uuid"]] > speed_sort_keys[best_suit[position]["uuid"]]):
            best_suit[position] = item
    result = None
    for required in combinations(SPEED_POSITIONS, 4) if suit_name else [()]:
        chosen = [best_suit.get(position) if position in required else best.get(position) for position in SPEED_POSITIONS]
        if not all(chosen):
            continue
        exact = sum(speed_values[item["uuid"]] for item in chosen)
        candidate = {"total_speed": round(exact, 2), "exact_total_speed": round(exact, 6), "required_suit_positions": list(required), "removed_uuids": [item["uuid"] for item in chosen], "items": [speed_lineup_item(item, speed_values) for item in chosen]}
        if result is None or lineup_sort_key(candidate) > lineup_sort_key(result):
            result = candidate
    return result


def raw_speed_value(item):
    main, inherent = item.get("main_attribute") or {}, item.get("inherent_attribute") or {}
    main_speed = main.get("number", 0.0) if main.get("name") == SPEED_ATTRIBUTE else 0.0
    inherent_speed = inherent.get("number", 0.0) if inherent.get("name") == SPEED_ATTRIBUTE else 0.0
    rolls = item.get("raw_rolls") or []
    if rolls:
        return main_speed + inherent_speed + sum(as_float(roll.get("coefficient")) * RAW_ATTR_ROLL_BASE["speedAdditionVal"] for roll in rolls if roll.get("code") == "speedAdditionVal")
    return as_float((item.get("attributes_map") or {}).get(SPEED_ATTRIBUTE)) + inherent_speed


def sub_attribute_value(item, name):
    return next((attribute["number"] for attribute in item["sub_attributes"] if attribute["name"] == name), None)


def speed_roll_count(item):
    return sum(roll.get("code") == "speedAdditionVal" for roll in item.get("raw_rolls", []))


def speed_item_sort_key(item, values):
    return values[item["uuid"]], as_int(item.get("stars")), as_int(item.get("level")), -as_int(item.get("suit_id")), item.get("uuid") or ""


def lineup_sort_key(lineup):
    return lineup["exact_total_speed"], tuple(-position for position in lineup["required_suit_positions"]), tuple(lineup["removed_uuids"])


def speed_lineup_item(item, values):
    return {"uuid": item["uuid"], "name": item["name"], "position": item["position"], "position_name": item["position_name"], "stars": item["stars"], "level": item["level"], "speed": round(values[item["uuid"]], 6), "rendered_speed": as_float((item.get("attributes_map") or {}).get(SPEED_ATTRIBUTE)), "main_attribute": item["main_attribute"], "sub_attributes": item["sub_attributes"]}


def landmark_item(item):
    return {"uuid": item["uuid"], "name": item["name"], "position": item["position"], "position_name": item["position_name"], "stars": item["stars"], "level": item["level"], "secondary_speed": sub_attribute_value(item, SPEED_ATTRIBUTE), "speed_roll_count": speed_roll_count(item), "main_attribute": item["main_attribute"], "sub_attributes": item["sub_attributes"], "raw_rolls": item["raw_rolls"], "enhancement_history": item.get("enhancement_history") or enhancement_history(item.get("raw_rolls", []), as_int(item.get("level")))}


def counter_dict(values):
    return dict(Counter(values).most_common())
