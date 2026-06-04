from __future__ import annotations

from typing import Any

from ..game_config import load_game_config
from .assets import analyze_assets
from .frames import analyze_frames
from .heroes import analyze_heroes
from .honors import analyze_honors
from .hunlings import analyze_hunlings
from .overview import analyze_overview
from .skins import analyze_skins
from .yinyangshu import analyze_yinyangshu


def analyze_role(
    equip_data: Any,
    config: dict[str, Any] | None = None,
) -> dict[str, Any]:
    if not isinstance(equip_data, dict):
        return {}
    warnings = []
    if config is None:
        try:
            config = load_game_config()
        except Exception as exc:
            config = {}
            warnings.append(f"official game config unavailable: {exc}")
    result = {
        "schema_version": "0.3.0",
        "overview": analyze_overview(equip_data),
        "heroes": analyze_heroes(equip_data, config),
        "assets": analyze_assets(equip_data, config),
        "skins": analyze_skins(equip_data, config),
        "hunlings": analyze_hunlings(equip_data, config),
        "frames": analyze_frames(equip_data, config),
        "honors": analyze_honors(equip_data, config),
        "yinyangshu": analyze_yinyangshu(equip_data, config),
        "coverage": {"public_data_only": True, "config_loaded": bool(config)},
    }
    if warnings:
        result["warnings"] = warnings
    return result
