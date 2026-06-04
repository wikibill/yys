from __future__ import annotations

from typing import Any

from .common import as_int, counter_dict
from .config.heroes import (
    COUNT_KEYS,
    DAMO_NAMES,
    FRAGMENT_REQUIREMENTS,
    GALLERY_RARITIES,
    RARITY_NAMES,
    UNCOLLECTED_TICKET_PATTERNS,
)
from .config.yinyangshu import ONMYOJI_HERO_IDS

def analyze_heroes(data: dict[str, Any], config: dict[str, Any]) -> dict[str, Any]:
    heroes = data.get("heroes") if isinstance(data.get("heroes"), dict) else {}
    fragments = data.get("hero_fragment") if isinstance(data.get("hero_fragment"), dict) else {}
    gallery = hero_history(data.get("hero_history"), config)
    units = [
        hero_unit(uid, hero)
        for uid, hero in heroes.items()
        if isinstance(hero, dict) and as_int(hero.get("heroId")) not in ONMYOJI_HERO_IDS
    ]
    missing = missing_gallery(gallery, fragments, config)
    damo = analyze_damo(data.get("damo_count_dict"))
    uncollected_tickets = analyze_uncollected_tickets(data)
    return {
        "unit_count": len(units),
        "unique_owned_count": len({unit["hero_id"] for unit in units if unit["hero_id"]}),
        "full_skill_unit_count": sum(unit["is_full_skill"] for unit in units),
        "six_star_unit_count": sum(unit["stars"] == 6 for unit in units),
        "by_rarity": counter_dict(unit["rarity_name"] for unit in units),
        "gallery": gallery,
        "missing_gallery": missing,
        "missing_gallery_count": len(missing),
        "synthesizable_missing": [item for item in missing if item["can_synthesize"]],
        "synthesizable_missing_count": sum(item["can_synthesize"] for item in missing),
        "damo": damo,
        "yuxing_damo_count": damo["by_type"]["411"]["total"],
        "uncollected_tickets": uncollected_tickets,
        "uncollected_ticket_count": sum(item["count"] for item in uncollected_tickets),
        "units": units,
    }


def hero_unit(uid: str, hero: dict[str, Any]) -> dict[str, Any]:
    skill_levels = [
        {"skill_id": skill[0], "level": as_int(skill[1])}
        for skill in hero.get("skinfo") or []
        if isinstance(skill, list) and len(skill) >= 2
    ]
    rarity = as_int(hero.get("rarity"))
    return {
        "uid": uid,
        "hero_id": as_int(hero.get("heroId")),
        "name": hero.get("name"),
        "rarity": rarity,
        "rarity_name": RARITY_NAMES.get(rarity, str(rarity)),
        "stars": as_int(hero.get("star")),
        "level": as_int(hero.get("level")),
        "awake": bool(hero.get("awake")),
        "locked": bool(hero.get("lock")),
        "skill_levels": skill_levels,
        "is_full_skill": bool(skill_levels) and all(skill["level"] >= 5 for skill in skill_levels),
    }


def hero_history(raw_history: Any, config: dict[str, Any]) -> dict[str, Any]:
    raw_history = raw_history if isinstance(raw_history, dict) else {}
    hero_info = config.get("hero_info") if isinstance(config.get("hero_info"), dict) else {}
    result = {}
    for rarity in GALLERY_RARITIES:
        raw = raw_history.get(rarity) if isinstance(raw_history.get(rarity), dict) else {}
        entries = {}
        for hero_id, value in raw.items():
            if hero_id in {"got", "all"} or not isinstance(value, list):
                continue
            entries[str(hero_id)] = {
                "hero_id": as_int(hero_id),
                "name": value[0] if value else None,
                "owned": bool(value[1]) if len(value) >= 2 else False,
            }
        configured = hero_info.get(f"{rarity}_hero")
        if isinstance(configured, dict):
            for hero_id, value in configured.items():
                if str(hero_id) not in entries and isinstance(value, dict):
                    entries[str(hero_id)] = {
                        "hero_id": as_int(hero_id),
                        "name": value.get("name"),
                        "owned": False,
                    }
        got = as_int(raw.get("got")) or sum(item["owned"] for item in entries.values())
        total = as_int(raw.get("all")) or len(entries)
        complete = bool(total) and got >= total
        result[rarity] = {
            "got": got,
            "total": total,
            "complete": complete,
            "missing": [] if complete else [item for item in entries.values() if not item["owned"]],
        }
    return result


def missing_gallery(
    gallery: dict[str, Any],
    fragments: dict[str, Any],
    config: dict[str, Any],
) -> list[dict[str, Any]]:
    fragments_by_id = {
        as_int(value.get("hero_id")): value
        for value in fragments.values()
        if isinstance(value, dict) and value.get("hero_id")
    }
    rarity_by_id = {
        as_int(entry[0]): as_int(entry[2])
        for entry in config.get("hero_list") or []
        if isinstance(entry, list) and len(entry) >= 3
    }
    result = []
    for rarity in GALLERY_RARITIES:
        if gallery.get(rarity, {}).get("complete"):
            continue
        for hero in gallery.get(rarity, {}).get("missing", []):
            fragment = fragments_by_id.get(hero["hero_id"], {})
            threshold = FRAGMENT_REQUIREMENTS.get(rarity_by_id.get(hero["hero_id"]))
            count = as_int(fragment.get("num"))
            result.append(
                {
                    **hero,
                    "rarity": rarity.upper(),
                    "fragment_count": count,
                    "synthesis_threshold": threshold,
                    "can_synthesize": bool(threshold) and count >= threshold,
                }
            )
    return result


def analyze_damo(raw: Any) -> dict[str, Any]:
    raw = raw if isinstance(raw, dict) else {}
    by_type = {
        damo_id: {"id": damo_id, "name": name, "total": 0, "by_star": {}}
        for damo_id, name in DAMO_NAMES.items()
    }
    for stars, values in raw.items():
        if not isinstance(values, dict):
            continue
        for damo_id, count in values.items():
            if damo_id in by_type:
                numeric_count = as_int(count)
                by_type[damo_id]["total"] += numeric_count
                by_type[damo_id]["by_star"][str(stars)] = numeric_count
    return {"by_type": by_type, "total": sum(item["total"] for item in by_type.values())}


def analyze_uncollected_tickets(data: Any) -> list[dict[str, Any]]:
    found: dict[str, dict[str, Any]] = {}

    def add(label: str, count: int, path: str) -> None:
        if count <= 0:
            return
        entry = found.setdefault(label, {"label": label, "count": 0, "sources": []})
        entry["count"] += count
        entry["sources"].append(path)

    def walk(value: Any, path: str) -> None:
        if isinstance(value, dict):
            text = _ticket_text(value)
            label = _ticket_label(text)
            if label:
                add(label, _count_from_mapping(value), path)
                return
            for key, child in value.items():
                key_label = _ticket_label(str(key))
                if key_label:
                    add(key_label, _count_from_value(child), f"{path}.{key}" if path else str(key))
                    continue
                walk(child, f"{path}.{key}" if path else str(key))
        elif isinstance(value, list):
            for index, child in enumerate(value):
                walk(child, f"{path}[{index}]")

    walk(data, "")
    return sorted(found.values(), key=lambda item: item["label"])


def _ticket_text(value: dict[str, Any]) -> str:
    parts = []
    for key in ("name", "label", "desc", "title", "type", "key"):
        if value.get(key) not in (None, ""):
            parts.append(str(value[key]))
    return " ".join(parts)


def _ticket_label(text: str) -> str | None:
    lowered = text.lower()
    for label, needles in UNCOLLECTED_TICKET_PATTERNS:
        if all(needle in lowered for needle in needles):
            return label
    if "uncollected" in lowered or "not_collected" in lowered or "notcollected" in lowered:
        if "500" in lowered:
            return "\u0035\u0030\u0030\u5929\u672a\u6536\u5f55"
        if "999" in lowered:
            return "\u0039\u0039\u0039\u5929\u672a\u6536\u5f55"
        if "ssr" in lowered and "sp" in lowered:
            return "SSR/SP\u672a\u6536\u5f55"
    return None


def _count_from_mapping(value: dict[str, Any]) -> int:
    for key in COUNT_KEYS:
        if key in value:
            return max(0, as_int(value.get(key)))
    return 1


def _count_from_value(value: Any) -> int:
    if isinstance(value, dict):
        return _count_from_mapping(value)
    if isinstance(value, (int, float, str)):
        return max(0, as_int(value))
    if value is True:
        return 1
    return 0
