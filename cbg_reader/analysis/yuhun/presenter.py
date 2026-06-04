from __future__ import annotations

from typing import Any

SPEED = "\u901f\u5ea6"
ATTACK = "\u653b\u51fb"
ATTACK_BONUS = "\u653b\u51fb\u52a0\u6210"
CRIT = "\u66b4\u51fb"
CRIT_DAMAGE = "\u66b4\u51fb\u4f24\u5bb3"
EFFECT_HIT = "\u6548\u679c\u547d\u4e2d"
EFFECT_RESIST = "\u6548\u679c\u62b5\u6297"
HP = "\u751f\u547d"
HP_BONUS = "\u751f\u547d\u52a0\u6210"
DEFENSE = "\u9632\u5fa1"
DEFENSE_BONUS = "\u9632\u5fa1\u52a0\u6210"
POSITIONS = tuple(f"{position}\u53f7\u4f4d" for position in range(1, 7))

SCORE_CATEGORIES = (
    {
        "key": "damage",
        "label": "\u8f93\u51fa",
        "description": "\u770b\u653b\u51fb\u3001\u66b4\u51fb\u548c\u66b4\u51fb\u4f24\u5bb3\uff0c\u9002\u5408 PVE/PVP \u8f93\u51fa\u5f0f\u795e\u521d\u7b5b\u3002",
        "weights": {ATTACK_BONUS: 0.45, CRIT_DAMAGE: 0.65, CRIT: 0.45, ATTACK: 0.015, SPEED: 1.0},
    },
    {
        "key": "speed",
        "label": "\u901f\u5ea6",
        "description": "\u901f\u5ea6\u6743\u91cd\u6700\u9ad8\uff0c\u7528\u4e8e\u62c9\u6761\u3001\u4e00\u901f\u548c\u62a2\u5148\u624b\u5fa1\u9b42\u3002",
        "weights": {SPEED: 6.0, EFFECT_HIT: 0.2, EFFECT_RESIST: 0.2},
    },
    {
        "key": "control",
        "label": "\u547d\u4e2d\u62b5\u6297",
        "description": "\u517c\u770b\u901f\u5ea6\u3001\u6548\u679c\u547d\u4e2d\u548c\u6548\u679c\u62b5\u6297\uff0c\u9002\u5408\u63a7\u5236\u4e0e\u8f85\u52a9\u3002",
        "weights": {SPEED: 4.0, EFFECT_HIT: 0.8, EFFECT_RESIST: 0.55},
    },
    {
        "key": "survival",
        "label": "\u751f\u5b58",
        "description": "\u770b\u751f\u547d\u3001\u9632\u5fa1\u4e0e\u901f\u5ea6\uff0c\u7528\u4e8e\u8089\u5ea6\u548c\u8f85\u52a9\u5fa1\u9b42\u521d\u7b5b\u3002",
        "weights": {HP_BONUS: 0.45, DEFENSE_BONUS: 0.45, HP: 0.01, DEFENSE: 0.05, SPEED: 1.2},
    },
)


def present_yuhun(analysis: dict[str, Any]) -> dict[str, Any]:
    items = analysis.get("items") or []
    metrics = analysis.get("speed_metrics") or {}
    landmarks = analysis.get("landmarks") or {}
    return {
        "summary": analysis.get("summary") or {},
        "full_speed_count": metrics.get("full_speed_count", 0),
        "landmark_counts": {
            "head": _landmark_count(landmarks, metrics, "head", "head_count"),
            "tail": _landmark_count(landmarks, metrics, "tail", "tail_count"),
            "foot": _landmark_count(landmarks, metrics, "foot", "foot_count"),
        },
        "full_speed_summary": _full_speed_summary(items, landmarks),
        "score_summary": _score_summary(items),
        "default_speed_tiers": (analysis.get("speed_tiers") or {}).get("scattered") or {"tiers": []},
        "available_speed_categories": [
            {"key": "scattered", "label": "\u6563\u4ef6"},
            {"key": "effect_hit", "label": "\u6548\u679c\u547d\u4e2d"},
            {"key": "effect_resist", "label": "\u6548\u679c\u62b5\u6297"},
            {"key": "suit", "label": "\u6307\u5b9a\u5957\u88c5"},
        ],
        "warnings": analysis.get("warnings") or [],
    }


def _landmark_count(landmarks: dict[str, Any], metrics: dict[str, Any], key: str, metric_key: str) -> int:
    landmark = landmarks.get(key) if isinstance(landmarks.get(key), dict) else {}
    return landmark.get("count", metrics.get(metric_key, 0))


def _full_speed_summary(items: list[dict[str, Any]], landmarks: dict[str, Any]) -> list[dict[str, Any]]:
    grouped = {position: [] for position in POSITIONS}
    landmark_labels = _landmark_labels(landmarks)
    for item in items:
        if not item.get("is_level_15") or _speed_roll_count(item) < 6:
            continue
        speed = _sub_attribute_speed(item)
        if speed is None:
            continue
        entry = {"name": item["name"], "speed": speed}
        label = landmark_labels.get(item.get("uuid"))
        if label:
            entry["landmark_label"] = label
        grouped[item["position_name"]].append(entry)
    return [
        {
            "position": position,
            "count": len(grouped[position]),
            "items": sorted(grouped[position], key=_full_speed_sort_key),
        }
        for position in POSITIONS
    ]


def _full_speed_sort_key(item: dict[str, Any]) -> tuple[int, float, str]:
    return (0 if item.get("landmark_label") else 1, -item["speed"], item["name"])


def _landmark_labels(landmarks: dict[str, Any]) -> dict[str, str]:
    result = {}
    for key, label in (("head", "\u5934"), ("tail", "\u5c3e"), ("foot", "\u811a")):
        landmark = landmarks.get(key) if isinstance(landmarks.get(key), dict) else {}
        for item in landmark.get("items") or []:
            uuid = item.get("uuid") if isinstance(item, dict) else None
            if uuid:
                result[str(uuid)] = label
    return result


def _sub_attribute_speed(item: dict[str, Any]) -> float | None:
    for attribute in item.get("sub_attributes") or []:
        if attribute.get("name") == SPEED:
            return attribute.get("number")
    return None


def _speed_roll_count(item: dict[str, Any]) -> int:
    return sum(roll.get("code") == "speedAdditionVal" for roll in item.get("raw_rolls") or [])


def _score_summary(items: list[dict[str, Any]]) -> dict[str, Any]:
    candidates = [item for item in items if item.get("is_level_15") and item.get("stars") == 6]
    categories = []
    for category in SCORE_CATEGORIES:
        scored = [_scored_item(item, category["weights"]) for item in candidates]
        scored = [item for item in scored if item["score"] > 0]
        scored.sort(key=lambda item: (-item["score"], item["position_name"], item["name"]))
        categories.append(
            {
                "key": category["key"],
                "label": category["label"],
                "description": category["description"],
                "item_count": len(scored),
                "average_score": round(sum(item["score"] for item in scored) / len(scored), 2) if scored else 0,
                "best_score": scored[0]["score"] if scored else 0,
                "display_items": scored[:8],
            }
        )
    return {
        "model_version": "basic_weighted_attrs_v1",
        "candidate_count": len(candidates),
        "categories": categories,
    }


def _scored_item(item: dict[str, Any], weights: dict[str, float]) -> dict[str, Any]:
    attrs = item.get("attributes_map") or {}
    contributions = []
    total = 0.0
    for name, weight in weights.items():
        value = float(attrs.get(name) or 0)
        contribution = value * weight
        if contribution > 0:
            contributions.append({"name": name, "value": round(value, 4), "score": round(contribution, 2)})
            total += contribution
    contributions.sort(key=lambda entry: entry["score"], reverse=True)
    main_attribute = item.get("main_attribute") if isinstance(item.get("main_attribute"), dict) else {}
    return {
        "uuid": item.get("uuid"),
        "name": item.get("name"),
        "position_name": item.get("position_name"),
        "level": item.get("level"),
        "stars": item.get("stars"),
        "main_attribute_name": main_attribute.get("name"),
        "score": round(total, 2),
        "highlights": contributions[:4],
    }
