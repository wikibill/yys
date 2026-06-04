from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from ..config.pve import (
    ATTACK,
    ATTACK_RATE,
    BOSS_SUITS,
    CRIT_DAMAGE,
    CRIT_RATE,
    OUTPUT_SUITS,
    PVE_PROFILES,
    TWO_PIECE_BONUSES,
)
from .constants import SPEED_POSITIONS
from .speed import raw_speed_value


@dataclass(frozen=True)
class _Profile:
    key: str
    label: str
    hero: dict[str, Any]
    output_suits: tuple[str, ...]
    boss_suits: tuple[str, ...]
    speed_requirement: float | None = None

    @property
    def required_yuhun_crit_rate(self) -> float:
        return 100.0 - self.hero["base_crit_rate"]

    @property
    def required_yuhun_speed(self) -> float:
        return max(0.0, (self.speed_requirement or 0.0) - self.hero["base_speed"])


@dataclass(frozen=True)
class _Stats:
    bonus_attack: float = 0.0
    crit_rate: float = 0.0
    crit_damage: float = 0.0
    speed: float = 0.0

    def __add__(self, other: "_Stats") -> "_Stats":
        return _Stats(
            round(self.bonus_attack + other.bonus_attack, 6),
            round(self.crit_rate + other.crit_rate, 2),
            round(self.crit_damage + other.crit_damage, 2),
            round(self.speed + other.speed, 6),
        )


@dataclass(frozen=True)
class _Choice:
    stats: _Stats
    items: tuple[dict[str, Any], ...]


class _PveItemIndex:
    def __init__(self, items: list[dict[str, Any]]) -> None:
        self._by_suit: dict[str, list[dict[str, Any]]] = {}
        self._order: dict[str, int] = {}
        for index, item in enumerate(items):
            if not item.get("is_level_15") or item.get("stars") != 6:
                continue
            name = item.get("name")
            if not name:
                continue
            self._order[item.get("uuid", str(index))] = index
            self._by_suit.setdefault(str(name), []).append(item)

    @property
    def indexed_count(self) -> int:
        return sum(len(items) for items in self._by_suit.values())

    def items_for_suits(self, suit_names: tuple[str, ...]) -> list[dict[str, Any]]:
        seen_suits: set[str] = set()
        candidates: list[dict[str, Any]] = []
        for suit_name in suit_names:
            if suit_name in seen_suits:
                continue
            seen_suits.add(suit_name)
            candidates.extend(self._by_suit.get(suit_name, []))
        return sorted(candidates, key=lambda item: self._order.get(item.get("uuid", ""), 0))


def pve_data_metrics(items: list[dict[str, Any]]) -> dict[str, Any]:
    profiles = tuple(
        _Profile(
            key=str(profile["key"]),
            label=str(profile["label"]),
            hero=profile["hero"],
            output_suits=tuple(profile["output_suits"]),
            boss_suits=tuple(profile["boss_suits"]),
            speed_requirement=profile.get("speed_requirement"),
        )
        for profile in PVE_PROFILES
    )
    index = _PveItemIndex(items)
    return {
        "metric": "total_attack_times_crit_damage",
        "scope": "public_level_15_six_star_yuhun",
        "crit_requirement": 100.0,
        "boss_suits": BOSS_SUITS,
        "output_suits": OUTPUT_SUITS,
        "indexed_item_count": index.indexed_count,
        "profiles": [_analyze_profile(index, profile) for profile in profiles],
    }


def _analyze_profile(index: _PveItemIndex, profile: _Profile) -> dict[str, Any]:
    eligible = index.items_for_suits(profile.output_suits + profile.boss_suits)
    pools = _build_pools(eligible, profile)
    builds = [
        _best_build(suit_name, boss_name, pools, profile)
        for suit_name in profile.output_suits
        for boss_name in profile.boss_suits
    ]
    available = [build for build in builds if build["available"]]
    return {
        "key": profile.key,
        "label": profile.label,
        "hero": profile.hero,
        "speed_requirement": profile.speed_requirement,
        "output_suits": profile.output_suits,
        "boss_suits": profile.boss_suits,
        "build_count": len(builds),
        "candidate_item_count": len(eligible),
        "available_build_count": len(available),
        "average_panel": round(sum(build["panel"] for build in available) / len(available), 2) if available else None,
        "best_build": max(available, key=_build_sort_key) if available else None,
        "builds": builds,
    }


def _build_pools(items: list[dict[str, Any]], profile: _Profile) -> dict[tuple[str, int], list[_Choice]]:
    pools: dict[tuple[str, int], list[_Choice]] = {}
    for item in items:
        key = (item["name"], item["position"])
        pools.setdefault(key, []).append(_Choice(_item_stats(item, profile), (item,)))
    return {key: _pareto_prune(choices, profile) for key, choices in pools.items()}


def _best_build(
    suit_name: str,
    boss_name: str,
    pools: dict[tuple[str, int], list[_Choice]],
    profile: _Profile,
) -> dict[str, Any]:
    best = _best_choice(suit_name, boss_name, pools, _bonus_stats(TWO_PIECE_BONUSES[suit_name], profile), profile)
    if best is None:
        return {"suit": suit_name, "boss_suit": boss_name, "available": False}
    return {"suit": suit_name, "boss_suit": boss_name, "available": True, **_present_choice(best, profile)}


def _item_stats(item: dict[str, Any], profile: _Profile) -> _Stats:
    attributes = item.get("attributes_map") or {}
    inherent = item.get("inherent_attribute") or {}
    inherent_name = inherent.get("name")
    inherent_number = _number(inherent.get("number"))
    return _Stats(
        bonus_attack=_number(attributes.get(ATTACK))
        + profile.hero["base_attack"]
        * (_number(attributes.get(ATTACK_RATE)) + (inherent_number if inherent_name == ATTACK_RATE else 0.0))
        / 100.0,
        crit_rate=_number(attributes.get(CRIT_RATE)) + (inherent_number if inherent_name == CRIT_RATE else 0.0),
        crit_damage=_number(attributes.get(CRIT_DAMAGE)) + (inherent_number if inherent_name == CRIT_DAMAGE else 0.0),
        speed=raw_speed_value(item),
    )


def _bonus_stats(bonus: dict[str, float], profile: _Profile) -> _Stats:
    return _Stats(
        bonus_attack=profile.hero["base_attack"] * bonus.get(ATTACK_RATE, 0.0) / 100.0,
        crit_rate=bonus.get(CRIT_RATE, 0.0),
        crit_damage=bonus.get(CRIT_DAMAGE, 0.0),
    )


def _pareto_prune(choices: list[_Choice], profile: _Profile) -> list[_Choice]:
    if not choices:
        return []
    if profile.speed_requirement is None:
        return _pareto_prune_without_speed(choices, profile)
    crit_values = sorted({_effective_crit_rate(choice.stats, profile) for choice in choices}, reverse=True)
    speed_values = sorted({_effective_speed(choice.stats, profile) for choice in choices}, reverse=True)
    crit_indexes = {value: index + 1 for index, value in enumerate(crit_values)}
    speed_indexes = {value: index + 1 for index, value in enumerate(speed_values)}
    maximum_crit_damage = [[float("-inf")] * (len(speed_values) + 1) for _ in range(len(crit_values) + 1)]
    result: list[_Choice] = []
    ordered = sorted(
        choices,
        key=lambda choice: (
            choice.stats.bonus_attack,
            _effective_crit_rate(choice.stats, profile),
            _effective_speed(choice.stats, profile),
            choice.stats.crit_damage,
        ),
        reverse=True,
    )
    for choice in ordered:
        crit_index = crit_indexes[_effective_crit_rate(choice.stats, profile)]
        speed_index = speed_indexes[_effective_speed(choice.stats, profile)]
        if _fenwick_2d_max(maximum_crit_damage, crit_index, speed_index) >= choice.stats.crit_damage:
            continue
        result.append(choice)
        _fenwick_2d_update(maximum_crit_damage, crit_index, speed_index, choice.stats.crit_damage)
    return result


def _pareto_prune_without_speed(choices: list[_Choice], profile: _Profile) -> list[_Choice]:
    crit_values = sorted({_effective_crit_rate(choice.stats, profile) for choice in choices}, reverse=True)
    crit_indexes = {value: index + 1 for index, value in enumerate(crit_values)}
    maximum_crit_damage = [float("-inf")] * (len(crit_values) + 1)
    result: list[_Choice] = []
    ordered = sorted(
        choices,
        key=lambda choice: (choice.stats.bonus_attack, _effective_crit_rate(choice.stats, profile), choice.stats.crit_damage),
        reverse=True,
    )
    for choice in ordered:
        crit_index = crit_indexes[_effective_crit_rate(choice.stats, profile)]
        if _fenwick_max(maximum_crit_damage, crit_index) >= choice.stats.crit_damage:
            continue
        result.append(choice)
        _fenwick_update(maximum_crit_damage, crit_index, choice.stats.crit_damage)
    return result


def _best_choice(
    suit_name: str,
    boss_name: str,
    pools: dict[tuple[str, int], list[_Choice]],
    bonus: _Stats,
    profile: _Profile,
) -> _Choice | None:
    if profile.speed_requirement is not None:
        return _best_choice_with_speed_requirement(suit_name, boss_name, pools, bonus, profile)
    frontiers = {0: [_Choice(bonus, ())]}
    for index, position in enumerate(SPEED_POSITIONS):
        next_frontiers: dict[int, list[_Choice]] = {}
        for regular_count, frontier in frontiers.items():
            boss_count = index - regular_count
            if regular_count < 4:
                _extend_frontier(next_frontiers, regular_count + 1, frontier, pools.get((suit_name, position), []))
            if boss_count < 2:
                _extend_frontier(next_frontiers, regular_count, frontier, pools.get((boss_name, position), []))
        frontiers = {count: _pareto_prune(frontier, profile) for count, frontier in next_frontiers.items()}
    return max(
        (
            choice
            for choice in frontiers.get(4, [])
            if _total_crit_rate(choice.stats, profile) >= 100.0
            and _total_speed(choice.stats, profile) >= (profile.speed_requirement or 0.0)
        ),
        key=lambda choice: _choice_sort_key(choice, profile),
        default=None,
    )


def _best_choice_with_speed_requirement(
    suit_name: str,
    boss_name: str,
    pools: dict[tuple[str, int], list[_Choice]],
    bonus: _Stats,
    profile: _Profile,
) -> _Choice | None:
    left = _half_frontiers((1, 2, 3), suit_name, boss_name, pools, bonus, profile)
    right = _half_frontiers((4, 5, 6), suit_name, boss_name, pools, _Stats(), profile)
    best: _Choice | None = None
    for regular_count, left_choices in left.items():
        candidate = _best_pair(left_choices, right.get(4 - regular_count, []), profile, best)
        if candidate is not None and (best is None or _choice_sort_key(candidate, profile) > _choice_sort_key(best, profile)):
            best = candidate
    return best


def _half_frontiers(
    positions: tuple[int, ...],
    suit_name: str,
    boss_name: str,
    pools: dict[tuple[str, int], list[_Choice]],
    initial: _Stats,
    profile: _Profile,
) -> dict[int, list[_Choice]]:
    frontiers = {0: [_Choice(initial, ())]}
    for position in positions:
        next_frontiers: dict[int, list[_Choice]] = {}
        for regular_count, left_choices in frontiers.items():
            _extend_frontier(next_frontiers, regular_count + 1, left_choices, pools.get((suit_name, position), []))
            _extend_frontier(next_frontiers, regular_count, left_choices, pools.get((boss_name, position), []))
        frontiers = next_frontiers
    return {count: _pareto_prune(frontier, profile) for count, frontier in frontiers.items()}


def _best_pair(
    left_choices: list[_Choice],
    right_choices: list[_Choice],
    profile: _Profile,
    current_best: _Choice | None,
) -> _Choice | None:
    if not left_choices or not right_choices:
        return current_best
    base_attack = profile.hero["base_attack"]
    base_crit_damage = profile.hero["base_crit_damage"]
    required_crit_rate = 100.0 - profile.hero["base_crit_rate"]
    required_speed = (profile.speed_requirement or 0.0) - profile.hero["base_speed"]
    right_values = sorted(
        [
            (
                choice.stats.bonus_attack,
                choice.stats.crit_damage,
                choice.stats.crit_rate,
                choice.stats.speed,
                choice,
            )
            for choice in right_choices
        ],
        key=lambda value: value[:4],
    )
    right_values.reverse()
    suffix_crit_damage = [0.0] * len(right_values)
    maximum = float("-inf")
    for index in range(len(right_values) - 1, -1, -1):
        maximum = max(maximum, right_values[index][1])
        suffix_crit_damage[index] = maximum
    maximum_right_attack = right_values[0][0]
    maximum_right_crit_damage = suffix_crit_damage[0]
    left_values = sorted(
        [
            (
                (base_attack + choice.stats.bonus_attack + maximum_right_attack)
                * (base_crit_damage + choice.stats.crit_damage + maximum_right_crit_damage),
                choice.stats.bonus_attack,
                choice.stats.crit_damage,
                choice.stats.crit_rate,
                choice.stats.speed,
                choice,
            )
            for choice in left_choices
        ],
        key=lambda value: value[:5],
    )
    left_values.reverse()
    best = current_best
    best_score = _score(best.stats, profile) * 100.0 if best is not None else float("-inf")
    for upper_bound, left_attack, left_crit_damage, left_crit_rate, left_speed, left in left_values:
        if upper_bound < best_score:
            break
        minimum_right_crit_rate = required_crit_rate - left_crit_rate
        minimum_right_speed = required_speed - left_speed
        for index, (right_attack, right_crit_damage, right_crit_rate, right_speed, right) in enumerate(right_values):
            if (base_attack + left_attack + right_attack) * (
                base_crit_damage + left_crit_damage + suffix_crit_damage[index]
            ) < best_score:
                break
            if right_crit_rate < minimum_right_crit_rate or right_speed < minimum_right_speed:
                continue
            score = (base_attack + left_attack + right_attack) * (base_crit_damage + left_crit_damage + right_crit_damage)
            if score < best_score:
                continue
            candidate = _Choice(left.stats + right.stats, left.items + right.items)
            if best is None or _choice_sort_key(candidate, profile) > _choice_sort_key(best, profile):
                best = candidate
                best_score = score
    return best


def _extend_frontier(
    frontiers: dict[int, list[_Choice]],
    regular_count: int,
    left_choices: list[_Choice],
    right_choices: list[_Choice],
) -> None:
    if not right_choices:
        return
    frontiers.setdefault(regular_count, []).extend(
        _Choice(left.stats + right.stats, left.items + right.items)
        for left in left_choices
        for right in right_choices
    )


def _fenwick_2d_max(tree: list[list[float]], x: int, y: int) -> float:
    result = float("-inf")
    while x > 0:
        index = y
        while index > 0:
            result = max(result, tree[x][index])
            index -= index & -index
        x -= x & -x
    return result


def _fenwick_max(tree: list[float], index: int) -> float:
    result = float("-inf")
    while index > 0:
        result = max(result, tree[index])
        index -= index & -index
    return result


def _fenwick_update(tree: list[float], index: int, value: float) -> None:
    while index < len(tree):
        tree[index] = max(tree[index], value)
        index += index & -index


def _fenwick_2d_update(tree: list[list[float]], x: int, y: int, value: float) -> None:
    while x < len(tree):
        index = y
        while index < len(tree[x]):
            tree[x][index] = max(tree[x][index], value)
            index += index & -index
        x += x & -x


def _present_choice(choice: _Choice, profile: _Profile) -> dict[str, Any]:
    stats = choice.stats
    total_attack = _total_attack(stats, profile)
    total_crit_damage = profile.hero["base_crit_damage"] + stats.crit_damage
    return {
        "panel": round(total_attack * total_crit_damage / 100.0, 2),
        "base_attack": profile.hero["base_attack"],
        "bonus_attack": round(total_attack - profile.hero["base_attack"], 2),
        "total_attack": round(total_attack, 2),
        "speed": round(_total_speed(stats, profile), 2),
        "crit_rate": round(_total_crit_rate(stats, profile), 2),
        "crit_damage": round(total_crit_damage, 2),
        "items": [
            {
                "uuid": item["uuid"],
                "name": item["name"],
                "position": item["position"],
                "position_name": item["position_name"],
                "attributes": item.get("attributes") or [],
                "main_attribute": item.get("main_attribute"),
                "sub_attributes": item.get("sub_attributes") or [],
                "inherent_attribute": item.get("inherent_attribute"),
            }
            for item in choice.items
        ],
    }


def _total_attack(stats: _Stats, profile: _Profile) -> float:
    return profile.hero["base_attack"] + stats.bonus_attack


def _total_crit_rate(stats: _Stats, profile: _Profile) -> float:
    return profile.hero["base_crit_rate"] + stats.crit_rate


def _total_speed(stats: _Stats, profile: _Profile) -> float:
    return profile.hero["base_speed"] + stats.speed


def _effective_crit_rate(stats: _Stats, profile: _Profile) -> float:
    return min(profile.required_yuhun_crit_rate, stats.crit_rate)


def _effective_speed(stats: _Stats, profile: _Profile) -> float:
    return min(profile.required_yuhun_speed, stats.speed)


def _choice_sort_key(choice: _Choice, profile: _Profile) -> tuple[float, float, float, float, tuple[str, ...]]:
    return (
        _score(choice.stats, profile),
        _total_crit_rate(choice.stats, profile),
        _total_attack(choice.stats, profile),
        _total_speed(choice.stats, profile),
        tuple(item.get("uuid", "") for item in choice.items),
    )


def _score(stats: _Stats, profile: _Profile) -> float:
    return _total_attack(stats, profile) * (profile.hero["base_crit_damage"] + stats.crit_damage) / 100.0


def _build_sort_key(build: dict[str, Any]) -> tuple[float, float, float, float]:
    return build.get("panel", 0.0), build.get("crit_rate", 0.0), build.get("total_attack", 0.0), build.get("speed", 0.0)


def _number(value: Any) -> float:
    try:
        return float(value or 0.0)
    except (TypeError, ValueError):
        return 0.0


__all__ = ["pve_data_metrics"]
