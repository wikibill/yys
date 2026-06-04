from __future__ import annotations

from typing import Any

from .common import as_int
from .config.yinyangshu import (
    ONMYOJI_HERO_IDS,
    ONMYOJI_MAX_LEVEL,
    YINYANGSHU_SKIN_CATALOG_KEYS,
    YINYANGSHU_SKIN_OWNED_ALIASES,
    YINYANGSHU_SUMMARY_ITEM_LIMIT,
)


def analyze_yinyangshu(data: dict[str, Any], config: dict[str, Any]) -> dict[str, Any]:
    items = _onmyoji_items(data)
    theme_catalog = _theme_catalog(config)
    theme_owned_ids = _theme_owned_ids(data, theme_catalog)
    max_level_count = sum(item["level"] >= ONMYOJI_MAX_LEVEL for item in items)
    return {
        "available": bool(items),
        "owned_count": len(items),
        "onmyoji_count": len(items),
        "max_level_count": max_level_count,
        "average_skill_level": _average_skill_level(items),
        "catalog_available": bool(ONMYOJI_HERO_IDS),
        "detailed_progression_available": bool(items),
        "complete": bool(items) and max_level_count == len(items),
        "display_mode": "progression",
        "display_items": items[:YINYANGSHU_SUMMARY_ITEM_LIMIT],
        "remaining_count": max(0, len(items) - YINYANGSHU_SUMMARY_ITEM_LIMIT),
        "items": items,
        "theme_owned_count": len(theme_owned_ids),
        "theme_items": [_theme_item(item_id, theme_catalog) for item_id in sorted(theme_owned_ids)],
    }


def _onmyoji_items(data: dict[str, Any]) -> list[dict[str, Any]]:
    heroes = data.get("heroes") if isinstance(data.get("heroes"), dict) else {}
    items: list[dict[str, Any]] = []
    for uid, raw in heroes.items():
        if not isinstance(raw, dict):
            continue
        hero_id = as_int(raw.get("heroId") or raw.get("hero_id") or raw.get("id"))
        if hero_id not in ONMYOJI_HERO_IDS and not _looks_like_onmyoji(raw):
            continue
        skills = _skills(raw.get("skinfo"))
        selected = [as_int(skill_id) for skill_id in raw.get("selectSkills") or [] if as_int(skill_id)]
        level = as_int(raw.get("level") or raw.get("lv"))
        item = {
            "uid": str(uid),
            "hero_id": hero_id,
            "name": str(raw.get("name") or ONMYOJI_HERO_IDS.get(hero_id) or hero_id or uid),
            "level": level,
            "max_level": ONMYOJI_MAX_LEVEL,
            "skill_count": len(skills),
            "min_skill_level": min((skill["level"] for skill in skills), default=0),
            "max_skill_level": max((skill["level"] for skill in skills), default=0),
            "total_skill_level": sum(skill["level"] for skill in skills),
            "selected_skills": selected,
            "skills": skills,
        }
        item["skill_summary"] = _skill_summary(item)
        items.append(item)
    return sorted(items, key=lambda item: (item["hero_id"] or 9999, item["name"]))


def _looks_like_onmyoji(raw: dict[str, Any]) -> bool:
    skill_ids = [skill["skill_id"] for skill in _skills(raw.get("skinfo"))]
    return bool(skill_ids) and all(900 <= skill_id < 10000 for skill_id in skill_ids) and any(
        1000 <= skill_id < 2000 for skill_id in skill_ids
    )


def _skills(raw: Any) -> list[dict[str, Any]]:
    result: list[dict[str, Any]] = []
    if not isinstance(raw, list):
        return result
    for item in raw:
        skill_kind = ""
        if isinstance(item, dict):
            skill_id = as_int(item.get("skill_id") or item.get("skillId") or item.get("id"))
            level = as_int(item.get("level") or item.get("lv"))
            name = item.get("name")
            skill_kind = _skill_kind(item)
        elif isinstance(item, (list, tuple)) and len(item) >= 2:
            skill_id = as_int(item[0])
            level = as_int(item[1])
            name = item[3] if len(item) >= 4 else None
            skill_kind = str(item[4]) if len(item) >= 5 and item[4] not in (None, "") else ""
        else:
            continue
        if skill_id:
            result.append(
                {
                    "skill_id": skill_id,
                    "name": str(name) if name not in (None, "") else None,
                    "level": level,
                    "skill_kind": skill_kind or None,
                    "passive": _is_passive_skill(skill_kind),
                }
            )
    return sorted(result, key=lambda item: item["skill_id"])


def _skill_kind(item: dict[str, Any]) -> str:
    for key in ("kind", "type", "skill_type", "skillType", "category", "slot", "key"):
        value = item.get(key)
        if value not in (None, ""):
            return str(value)
    return ""


def _is_passive_skill(skill_kind: str) -> bool:
    return str(skill_kind or "").strip().casefold().replace("_", "-") == "passive-skill"


def _skill_summary(item: dict[str, Any]) -> str:
    skills = item.get("skills") or []
    if not skills:
        return "暂无技能等级"
    levels = " / ".join(str(skill.get("level", 0)) for skill in skills)
    return f"{len(skills)} 个技能，等级 {levels}"


def _average_skill_level(items: list[dict[str, Any]]) -> float | None:
    levels = [skill["level"] for item in items for skill in item.get("skills") or []]
    if not levels:
        return None
    return round(sum(levels) / len(levels), 2)


def _theme_catalog(config: dict[str, Any]) -> dict[str, str]:
    result: dict[str, str] = {}
    for key in YINYANGSHU_SKIN_CATALOG_KEYS:
        result.update(_catalog(config.get(key)))
    return result


def _catalog(raw: Any) -> dict[str, str]:
    if not isinstance(raw, dict):
        return {}
    return {str(item_id): str(value.get("name") if isinstance(value, dict) else value) for item_id, value in raw.items()}


def _theme_owned_ids(data: dict[str, Any], catalog: dict[str, str]) -> set[str]:
    raw_skin = data.get("skin") if isinstance(data.get("skin"), dict) else {}
    values = [raw_skin[alias] for alias in YINYANGSHU_SKIN_OWNED_ALIASES if alias in raw_skin]
    catalog_ids = set(catalog)
    owned: set[str] = set()
    for value in values:
        owned.update(_matched_ids(value, catalog_ids))
    return owned


def _matched_ids(value: Any, catalog_ids: set[str]) -> set[str]:
    matched: set[str] = set()
    if isinstance(value, dict):
        candidates = [*value.keys(), *value.values()]
    elif isinstance(value, (list, tuple, set)):
        candidates = value
    else:
        candidates = [value]
    for candidate in candidates:
        if isinstance(candidate, (dict, list, tuple, set)):
            matched.update(_matched_ids(candidate, catalog_ids))
        else:
            candidate_id = str(candidate)
            if not catalog_ids or candidate_id in catalog_ids:
                matched.add(candidate_id)
    return matched


def _theme_item(item_id: str, catalog: dict[str, str]) -> dict[str, str]:
    return {"id": item_id, "name": catalog.get(item_id) or item_id}
