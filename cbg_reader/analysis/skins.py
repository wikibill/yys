from __future__ import annotations

from typing import Any

from .common import as_int
from .config.skins import (
    COLLECTION_CATEGORY_SPECS,
    NON_SHIKIGAMI_PREFIXES,
    PREMIUM_COLLECTION_MARKERS,
    SKIN_CATEGORY_SPECS,
    SPECIAL_CARD_EXCLUSIONS,
    SUMMARY_ITEM_LIMIT,
)


def analyze_skins(data: dict[str, Any], config: dict[str, Any]) -> dict[str, Any]:
    raw = data.get("skin") if isinstance(data.get("skin"), dict) else {}
    shikigami_catalog = _shikigami_catalog(config)
    collection_catalog = _catalog(config.get("collection_skin_data"))
    shikigami_and_collection_owned = _matched_ids(
        raw.get("ss"),
        set(shikigami_catalog) | set(collection_catalog),
    )
    shikigami_owned = shikigami_and_collection_owned & set(shikigami_catalog)
    collection_owned = shikigami_and_collection_owned & set(collection_catalog)
    categories = [
        _category(key, label, _catalog(config.get(config_key)), _owned_ids(raw, aliases, config.get(config_key)))
        for key, label, config_key, aliases in SKIN_CATEGORY_SPECS
    ]
    categories.extend(
        _category(
            key,
            label,
            _collection_catalog(collection_catalog, kind),
            collection_owned,
        )
        for key, label, kind in COLLECTION_CATEGORY_SPECS
    )
    shikigami_skin = _category("shikigami", "式神皮肤", shikigami_catalog, shikigami_owned)
    shikigami_skin["official_owned_count"] = len(raw.get("ss") or [])
    categories.insert(0, shikigami_skin)
    return {
        "categories": categories,
        "shikigami_skin": shikigami_skin,
        "collection_skin_count": len(collection_owned),
        "fengzidu": as_int(data.get("fengzidu")),
        "special_skin_cards": _special_cards(data, config),
    }


def _category(
    key: str,
    label: str,
    catalog: dict[str, str],
    owned_ids: set[str],
) -> dict[str, Any]:
    catalog_ids = set(catalog)
    owned = sorted(owned_ids & catalog_ids)
    missing = sorted(catalog_ids - set(owned))
    show_missing = len(owned) > len(missing)
    selected_ids = missing if show_missing else owned
    selected = [{"id": skin_id, "name": catalog[skin_id]} for skin_id in selected_ids]
    return {
        "key": key,
        "label": label,
        "owned_count": len(owned),
        "catalog_count": len(catalog),
        "missing_count": len(missing),
        "complete": bool(catalog) and not missing,
        "display_mode": "missing" if show_missing else "owned",
        "display_items": selected[:SUMMARY_ITEM_LIMIT],
        "remaining_count": max(0, len(selected) - SUMMARY_ITEM_LIMIT),
        "owned": [{"id": skin_id, "name": catalog[skin_id]} for skin_id in owned],
        "missing": [{"id": skin_id, "name": catalog[skin_id]} for skin_id in missing],
    }


def _shikigami_catalog(config: dict[str, Any]) -> dict[str, str]:
    blacklist = {str(value) for value in config.get("skin_blacklist") or []}
    return {
        skin_id: name
        for skin_id, name in _catalog(config.get("skin_list")).items()
        if skin_id not in blacklist and not skin_id.startswith(NON_SHIKIGAMI_PREFIXES)
    }


def _owned_ids(raw: dict[str, Any], aliases: tuple[str, ...], catalog: Any) -> set[str]:
    values = next((raw[alias] for alias in aliases if alias in raw), raw.values())
    return _matched_ids(values, set(_catalog(catalog)))


def _matched_ids(values: Any, catalog_ids: set[str]) -> set[str]:
    matched = set()
    if isinstance(values, dict):
        candidates = [*values.keys(), *values.values()]
    elif isinstance(values, (list, tuple, set)):
        candidates = values
    else:
        candidates = [values]
    for value in candidates:
        if isinstance(value, (dict, list, tuple, set)):
            matched.update(_matched_ids(value, catalog_ids))
        elif str(value) in catalog_ids:
            matched.add(str(value))
    return matched


def _catalog(raw: Any) -> dict[str, str]:
    if not isinstance(raw, dict):
        return {}
    return {
        str(skin_id): str(value.get("name") if isinstance(value, dict) else value)
        for skin_id, value in raw.items()
    }


def _collection_catalog(catalog: dict[str, str], kind: str) -> dict[str, str]:
    if kind == "premium":
        return {skin_id: name for skin_id, name in catalog.items() if _is_premium_collection(name)}
    if kind == "standard":
        return {skin_id: name for skin_id, name in catalog.items() if not _is_premium_collection(name)}
    return catalog


def _is_premium_collection(name: str) -> bool:
    return any(marker in name for marker in PREMIUM_COLLECTION_MARKERS)


def _special_cards(data: dict[str, Any], config: dict[str, Any]) -> list[dict[str, Any]]:
    result = []
    for field in ("cbg_special_skin_list", "cbg_special_skin_list_2"):
        raw = data.get(field) if isinstance(data.get(field), dict) else {}
        names = config.get(field) if isinstance(config.get(field), dict) else {}
        for currency_id, count in raw.items():
            skin_id = str(currency_id).replace("currency_", "")
            if field == "cbg_special_skin_list" and skin_id in SPECIAL_CARD_EXCLUSIONS:
                continue
            numeric_count = as_int(count) - (1 if field == "cbg_special_skin_list_2" else 0)
            if numeric_count > 0:
                result.append({"id": skin_id, "name": names.get(skin_id), "count": numeric_count, "source": field})
    return result
