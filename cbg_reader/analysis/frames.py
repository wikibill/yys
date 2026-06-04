from __future__ import annotations

from typing import Any

from .common import as_int
from .config.frames import SPECIAL_FRAME_COUNT_RULES, VALUABLE_FRAME_NAMES, VALUABLE_FRAME_SPECS


def analyze_frames(data: dict[str, Any], config: dict[str, Any]) -> dict[str, Any]:
    frames = data.get("head_skin") if isinstance(data.get("head_skin"), dict) else {}
    counts = data.get("head_skin_count") if isinstance(data.get("head_skin_count"), dict) else {}
    catalog = config.get("head_skin_list") if isinstance(config.get("head_skin_list"), dict) else {}
    owned_ids = {str(frame_id) for frame_id in frames}
    valuable = _valuable_frames(owned_ids, frames, counts, catalog)
    return {
        "owned_count": len(owned_ids),
        "catalog_count": len(catalog),
        "valuable": valuable,
        "items": [{"id": frame_id, "name": name} for frame_id, name in frames.items()],
    }


def _valuable_frames(
    owned_ids: set[str],
    frames: dict[str, Any],
    counts: dict[str, Any],
    catalog: dict[str, Any],
) -> list[dict[str, Any]]:
    valuable: list[dict[str, Any]] = []
    seen: set[str] = set()
    for frame_id, name in VALUABLE_FRAME_SPECS:
        if frame_id in owned_ids or as_int(counts.get(frame_id)) > 0:
            valuable.append({"id": frame_id, "name": name, "count": _frame_count(frame_id, counts)})
            seen.add(frame_id)

    valuable_names = set(VALUABLE_FRAME_NAMES)
    for frame_id in sorted(owned_ids | {str(key) for key, value in counts.items() if as_int(value) > 0}):
        if frame_id in seen:
            continue
        name = _frame_name(frame_id, frames, catalog)
        if name in valuable_names:
            valuable.append({"id": frame_id, "name": name, "count": _frame_count(frame_id, counts)})
            seen.add(frame_id)

    for rule in SPECIAL_FRAME_COUNT_RULES:
        source_id = str(rule["source_id"])
        if as_int(counts.get(source_id)) >= as_int(rule.get("min_count")):
            valuable.append({"id": str(rule["id"]), "name": str(rule["name"]), "count": as_int(rule.get("count")) or 1})
    return valuable


def _frame_count(frame_id: str, counts: dict[str, Any]) -> int:
    return as_int(counts.get(frame_id)) or 1


def _frame_name(frame_id: str, frames: dict[str, Any], catalog: dict[str, Any]) -> str:
    raw_name = frames.get(frame_id)
    if raw_name not in (None, ""):
        return str(raw_name)
    catalog_item = catalog.get(frame_id)
    if isinstance(catalog_item, dict):
        name = catalog_item.get("name")
        if name not in (None, ""):
            return str(name)
    return frame_id
