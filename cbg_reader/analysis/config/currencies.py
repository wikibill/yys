from __future__ import annotations

# Currency ids that have already been verified against the rendered CBG page.
# Keep this table for stable product rules only. Runtime page-text inference can
# suggest new labels, but it should not silently write source files.
KNOWN_CURRENCY_LABELS: dict[str, str] = {
    "currency_900188": "金御札",
    "currency_900216": "八岐大蛇鳞片",
    "currency_900217": "大蛇的逆鳞",
    "currency_900218": "逢魔之魂",
    "currency_900215": "御灵境之钥",
    "currency_960010": "魅力",
    "currency_906058": "SP皮肤券",
    "currency_900273": "樱饼",
    "currency_900007": "百鬼夜行门票",
    "currency_900120": "式神挑战券",
    "currency_900041": "痴念之券",
}
