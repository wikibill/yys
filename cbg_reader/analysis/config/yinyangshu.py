from __future__ import annotations

ONMYOJI_HERO_IDS = {
    10: "晴明",
    11: "神乐",
    12: "八百比丘尼",
    13: "源博雅",
    15: "源赖光",
    16: "藤原道长",
}

ONMYOJI_MAX_LEVEL = 60

# CBG 的公开配置目前没有暴露阴阳术技能上限表。这里作为兜底表使用；
# 如果账号 JSON 的 skinfo 自带 max_level，会优先使用账号 JSON 中的值。
ONMYOJI_SKILL_MAX_LEVELS: dict[int, int] = {}
DEFAULT_ONMYOJI_SKILL_MAX_LEVEL = 5

YINYANGSHU_SKIN_CATALOG_KEYS = ("yinyangshu_skin",)
YINYANGSHU_SKIN_OWNED_ALIASES = ("yinyangshu", "yinyangshu_skin")
YINYANGSHU_SUMMARY_ITEM_LIMIT = 12
