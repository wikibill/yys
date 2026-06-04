from __future__ import annotations

SPECIAL_CARD_EXCLUSIONS = {"413564", "413891"}
NON_SHIKIGAMI_PREFIXES = ("410", "419")
SUMMARY_ITEM_LIMIT = 12
PREMIUM_COLLECTION_MARKERS = ("臻藏",)
COLLECTION_CATEGORY_SPECS = (
    ("collection", "典藏皮肤", "standard"),
    ("premium_collection", "臻藏皮肤", "premium"),
)
SKIN_CATEGORY_SPECS = (
    ("yard", "庭院皮肤", "yard_skin", ("yard", "yard_skin")),
    ("gamble", "召唤屋皮肤", "gamble_skin", ("gamble", "gamble_skin")),
    ("shishenlu", "式神录皮肤", "shishenlu_skin", ("shishenlu", "shishenlu_skin")),
    ("battle", "战斗主题", "battle_skin", ("battle", "battle_skin")),
    ("yinyangshu", "阴阳术主题", "yinyangshu_skin", ("yinyangshu", "yinyangshu_skin")),
)
