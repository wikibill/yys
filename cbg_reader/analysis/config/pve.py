from __future__ import annotations

ATTACK = "攻击"
ATTACK_RATE = "攻击加成"
CRIT_RATE = "暴击"
CRIT_DAMAGE = "暴击伤害"

PVE_HEROES = {
    "susanoo": {
        "name": "须佐之男",
        "level": 40,
        "stars": 6,
        "base_attack": 4154.0,
        "base_speed": 112.0,
        "base_crit_rate": 12.0,
        "base_crit_damage": 150.0,
    },
    "amaterasu": {
        "name": "天照",
        "level": 40,
        "stars": 6,
        "base_attack": 3886.0,
        "base_speed": 119.0,
        "base_crit_rate": 12.0,
        "base_crit_damage": 160.0,
    },
}

OUTPUT_SUITS = (
    "海月火玉",
    "破势",
    "隐念",
    "镇墓兽",
    "伤魂鸟",
    "兵主部",
    "狂骨",
    "片叶之苇",
)
BOSS_SUITS = ("荒骷髅", "鬼灵歌伎", "土蜘蛛")
TWO_PIECE_BONUSES = {
    "海月火玉": {CRIT_RATE: 15.0},
    "破势": {CRIT_RATE: 15.0},
    "隐念": {ATTACK_RATE: 15.0},
    "镇墓兽": {CRIT_RATE: 15.0},
    "伤魂鸟": {CRIT_RATE: 15.0},
    "兵主部": {ATTACK_RATE: 15.0},
    "狂骨": {ATTACK_RATE: 15.0},
    "片叶之苇": {CRIT_RATE: 15.0},
}
PVE_PROFILES = (
    {
        "key": "susanoo",
        "label": "常规 PVE（须佐之男）",
        "hero": PVE_HEROES["susanoo"],
        "output_suits": OUTPUT_SUITS,
        "boss_suits": BOSS_SUITS,
        "speed_requirement": None,
    },
    {
        "key": "hunwang_amaterasu",
        "label": "魂王天照",
        "hero": PVE_HEROES["amaterasu"],
        "output_suits": ("狂骨", "海月火玉", "隐念"),
        "boss_suits": ("鬼灵歌伎",),
        "speed_requirement": 152.0,
    },
)

