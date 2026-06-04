from __future__ import annotations

from typing import Any

from .constants import (
    FIXED_POSITION_MAIN_ATTRIBUTES,
    PERCENT_RAW_ATTR_CODES,
    POSITION_NAMES,
    RAW_ATTR_NAMES,
    RAW_ATTR_ROLL_BASE,
    SPEED_ATTRIBUTE,
)


def analyze_item(
    uuid: str,
    raw: dict[str, Any],
    boss_equips: set[str],
    equipped_by_uuid: dict[str, dict[str, Any]],
    suits: dict[int, dict[str, Any]],
) -> dict[str, Any]:
    attributes = [attribute_pair(value) for value in raw.get("attrs") or []]
    attributes = [value for value in attributes if value]
    attrs_map: dict[str, float] = {"\u7b49\u7ea7": as_float(raw.get("level")), "\u661f\u7ea7": as_float(raw.get("qua"))}
    for attribute in attributes:
        attrs_map[attribute["name"]] = attrs_map.get(attribute["name"], 0.0) + attribute["number"]
    suit_id = as_int(raw.get("suitid"))
    inherent_attribute = attribute_pair(raw.get("single_attr"))
    raw_rolls = _raw_rolls(raw)
    has_obfuscated_attributes = any(_is_obfuscated(attribute["name"]) for attribute in attributes)
    if has_obfuscated_attributes:
        position = as_int(raw.get("pos"))
        main_attribute = _restore_main_attribute(attributes[0], position) if attributes else None
        sub_attributes = _restore_sub_attributes(raw_rolls)
        attributes = ([main_attribute] if main_attribute else []) + sub_attributes
        attrs_map = {"\u7b49\u7ea7": as_float(raw.get("level")), "\u661f\u7ea7": as_float(raw.get("qua"))}
        for attribute in attributes:
            attrs_map[attribute["name"]] = attrs_map.get(attribute["name"], 0.0) + attribute["number"]
    else:
        main_attribute = attributes[0] if attributes else None
        sub_attributes = attributes[1:]
    position = as_int(raw.get("pos"))
    suit = suits.get(suit_id) or {}
    return {
        "uuid": uuid,
        "item_id": raw.get("itemId"),
        "name": suit.get("name") or raw.get("name"),
        "suit_id": suit_id,
        "suit_effect": suits.get(suit_id),
        "icon": f"https://cbg-yys.res.netease.com/game_res/suit/{suit_id}.png",
        "position": position,
        "position_name": POSITION_NAMES.get(position, str(raw.get("pos"))),
        "stars": as_int(raw.get("qua")),
        "level": as_int(raw.get("level")),
        "is_level_15": as_int(raw.get("level")) == 15,
        "is_equipped": uuid in equipped_by_uuid,
        "equipped_hero": equipped_by_uuid.get(uuid),
        "is_boss": uuid in boss_equips or inherent_attribute is not None,
        "inherent_attribute": inherent_attribute,
        "main_attribute": main_attribute,
        "sub_attributes": sub_attributes,
        "attributes": attributes,
        "attributes_map": attrs_map,
        "raw_rolls": raw_rolls,
        "raw_roll_count": len(raw_rolls),
        "enhancement_history": enhancement_history(raw_rolls, as_int(raw.get("level"))),
        "locked": bool(raw.get("lock")),
        "new_get": raw.get("newGet"),
        "exp": raw.get("exp"),
        "is_useless": bool(raw.get("isuseless")),
        "has_obfuscated_attributes": has_obfuscated_attributes,
    }


def equipped_by_uuid(heroes: Any) -> dict[str, dict[str, Any]]:
    result = {}
    if not isinstance(heroes, dict):
        return result
    for hero_uid, hero in heroes.items():
        if not isinstance(hero, dict):
            continue
        info = {
            "uid": hero_uid,
            "hero_id": hero.get("heroId"),
            "name": hero.get("name"),
            "level": hero.get("level"),
            "stars": hero.get("star"),
            "rarity": hero.get("rarity"),
        }
        for uuid in hero.get("equips") or []:
            result[uuid] = info
    return result


def enhancement_history(raw_rolls: list[dict[str, Any]], level: int) -> dict[str, Any]:
    upgrade_count = min(len(raw_rolls), max(0, level // 3))
    initial_count = max(0, len(raw_rolls) - upgrade_count)
    totals: dict[str, float] = {}
    events = []
    for index, roll in enumerate(raw_rolls):
        name = roll["name"]
        base = RAW_ATTR_ROLL_BASE.get(roll["code"])
        exact = roll["coefficient"] * base if base is not None else None
        if exact is not None:
            totals[name] = totals.get(name, 0.0) + exact
        initial = index < initial_count
        events.append(
            {
                "phase": "initial" if initial else "enhance",
                "enhance_level": None if initial else (index - initial_count + 1) * 3,
                "code": roll["code"],
                "name": name,
                "coefficient": roll["coefficient"],
                "increment": round(exact, 4) if exact is not None else None,
                "attribute_total": round(totals[name], 4) if name in totals else None,
            }
        )
    return {"initial_attribute_count": initial_count, "enhancement_count": len(raw_rolls) - initial_count, "events": events}


def attribute_pair(value: Any) -> dict[str, Any] | None:
    if not isinstance(value, list) or len(value) < 2:
        return None
    return {"name": value[0], "value": value[1], "number": as_float(value[1])}


def as_int(value: Any) -> int:
    try:
        return int(value or 0)
    except (TypeError, ValueError):
        return 0


def as_float(value: Any) -> float:
    try:
        return float(str(value or 0).rstrip("%"))
    except (TypeError, ValueError):
        return 0.0


def _raw_rolls(raw: dict[str, Any]) -> list[dict[str, Any]]:
    result = []
    for value in raw.get("rattr") or []:
        if isinstance(value, list) and len(value) >= 2:
            coefficient = as_float(value[1])
            base = RAW_ATTR_ROLL_BASE.get(value[0])
            result.append(
                {
                    "code": value[0],
                    "name": RAW_ATTR_NAMES.get(value[0], value[0]),
                    "coefficient": coefficient,
                    "increment": round(coefficient * base, 4) if base is not None else None,
                }
            )
    return result


def _restore_main_attribute(attribute: dict[str, Any], position: int) -> dict[str, Any]:
    name = FIXED_POSITION_MAIN_ATTRIBUTES.get(position)
    value = str(attribute.get("value") or "")
    if position == 2 and not value.endswith("%"):
        name = SPEED_ATTRIBUTE
    elif position == 6 and value.endswith("%"):
        if attribute["number"] >= 80:
            name = "\u66b4\u51fb\u4f24\u5bb3"
        elif len(attribute["name"]) == 2:
            name = "\u66b4\u51fb"
    return {**attribute, "name": name or attribute["name"]}


def _restore_sub_attributes(raw_rolls: list[dict[str, Any]]) -> list[dict[str, Any]]:
    totals: dict[str, float] = {}
    codes = []
    for roll in raw_rolls:
        code = roll["code"]
        if code not in totals:
            codes.append(code)
            totals[code] = 0.0
        totals[code] += as_float(roll.get("increment"))
    return [
        {
            "name": RAW_ATTR_NAMES.get(code, code),
            "value": f"{totals[code]:.2f}{'%' if code in PERCENT_RAW_ATTR_CODES else ''}",
            "number": round(totals[code], 4),
        }
        for code in codes
    ]


def _is_obfuscated(name: Any) -> bool:
    return isinstance(name, str) and bool(name) and set(name) == {"?"}
