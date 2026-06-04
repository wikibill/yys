from __future__ import annotations

from typing import Any


def analyze_overview(data: dict[str, Any]) -> dict[str, Any]:
    return {
        "name": data.get("name"),
        "level": data.get("lv"),
        "origin_server_name": data.get("origin_server_name"),
        "sign_days": data.get("sign_days"),
        "pvp": {"stage": data.get("pvp_stage"), "score": data.get("pvp_score"), "rank": data.get("pvp_rank")},
        "trial_pvp": {
            "stage": data.get("trial_stage"),
            "score": data.get("trial_score"),
            "rank": data.get("trial_rank"),
        },
    }
