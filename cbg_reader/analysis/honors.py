from __future__ import annotations

from typing import Any

from .common import as_int
from .config.honors import VALUABLE_HONOR_IDS, VALUABLE_HONOR_NAME_PATTERNS


def analyze_honors(data: dict[str, Any], config: dict[str, Any]) -> dict[str, Any]:
    raw = data.get("honors") if isinstance(data.get("honors"), list) else []
    catalog = config.get("honor_list") if isinstance(config.get("honor_list"), dict) else {}
    details = data.get("honors_detail") if isinstance(data.get("honors_detail"), dict) else {}
    items = [_normalize_honor(honor_id, catalog, details) for honor_id in raw]
    return {
        "count": len(items),
        "valuable_count": sum(item["is_valuable"] for item in items),
        "valuable": [item for item in items if item["is_valuable"]],
        "items": items,
    }


def _normalize_honor(honor_id: Any, catalog: dict[str, Any], details: dict[str, Any]) -> dict[str, Any]:
    honor_id_text = str(honor_id)
    configured = catalog.get(honor_id_text)
    configured = configured if isinstance(configured, dict) else {}
    detail = details.get(honor_id_text)
    detail = detail if isinstance(detail, dict) else {}
    name = configured.get("name") or detail.get("name")
    description = configured.get("desc") or detail.get("desc")
    is_valuable = _is_valuable_honor(honor_id_text, name)
    return {
        "id": honor_id_text,
        "name": name,
        "description": description,
        "level": as_int(detail.get("level")),
        "is_valuable": is_valuable,
    }


def _is_valuable_honor(honor_id: str, name: Any) -> bool:
    if honor_id in VALUABLE_HONOR_IDS:
        return True
    if not isinstance(name, str):
        return False
    return any(pattern in name for pattern in VALUABLE_HONOR_NAME_PATTERNS)
