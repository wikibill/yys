from __future__ import annotations

from typing import Any

from .common import as_int, counter_dict

MARK_NAMES = {1: "\u6674\u660e", 2: "\u795e\u4e50", 3: "\u6e90\u535a\u96c5", 4: "\u516b\u767e\u6bd4\u4e18\u5c3c", 5: "\u6e90\u8d56\u5149"}


def analyze_hunlings(data: dict[str, Any], config: dict[str, Any]) -> dict[str, Any]:
    items = [item for item in data.get("hunlings") or [] if isinstance(item, dict)]
    catalog = config.get("qiling_list") if isinstance(config.get("qiling_list"), dict) else {}
    return {
        "count": len(items),
        "six_star_count": sum(as_int(item.get("star")) == 6 for item in items),
        "level_20_count": sum(as_int(item.get("lv")) == 20 for item in items),
        "shiny_count": sum(bool(item.get("shiny")) for item in items),
        "by_onmyoji": counter_dict(MARK_NAMES.get(as_int(item.get("mark_gid")), item.get("mark_gid")) for item in items),
        "items": [_normalize(item, catalog) for item in items],
    }


def _normalize(item: dict[str, Any], catalog: dict[str, Any]) -> dict[str, Any]:
    configured = catalog.get(str(item.get("id")))
    configured = configured if isinstance(configured, dict) else {}
    return {
        **item,
        "onmyoji": MARK_NAMES.get(as_int(item.get("mark_gid"))),
        "name": configured.get("name") or item.get("name"),
        "description": configured.get("desc"),
        "marks_detail": [
            {
                "id": as_int(mark_id),
                "name": (catalog.get(str(mark_id)) or {}).get("name"),
                "description": (catalog.get(str(mark_id)) or {}).get("desc"),
            }
            for mark_id in item.get("marks") or []
        ],
    }
