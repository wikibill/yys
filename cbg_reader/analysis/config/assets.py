from __future__ import annotations

ASSET_CATEGORY_LABELS = {
    "currency": "货币资产",
    "skin_tools": "皮肤道具",
    "yaozhige": "曜之阁",
    "realm_cards": "六星结界卡",
    "buffs": "加成时间",
    "misc_assets": "其余资产",
}

ASSET_SPECS = (
    ("goyu", "勾玉", ("货币资产", "玉类", "勾玉"), True, 10),
    ("hunyu", "魂玉", ("货币资产", "玉类", "魂玉"), True, 20),
    ("gameble_card", "神秘符咒", ("货币资产", "符咒", "神秘符咒"), True, 30),
    ("ar_gamble_card", "现世符咒", ("货币资产", "符咒", "现世符咒"), True, 40),
    ("money", "金币", ("货币资产", "基础资源", "金币"), True, 50),
    ("strength", "体力", ("货币资产", "基础资源", "体力"), True, 60),
    ("gouyu_card", "勾玉卡", ("货币资产", "卡券", "勾玉卡"), False, 70),
    ("soul_jade", "御札", ("货币资产", "兑换货币", "御札"), True, 80),
    ("medal", "勋章", ("货币资产", "竞技与社交", "勋章"), True, 90),
    ("honor_score", "荣誉", ("货币资产", "竞技与社交", "荣誉"), True, 100),
    ("redheart", "友情点", ("货币资产", "竞技与社交", "友情点"), False, 110),
    ("sp_coin", "SP 金币", ("货币资产", "特殊金币", "SP 金币"), False, 120),
    ("ssr_coin", "SSR 金币", ("货币资产", "特殊金币", "SSR 金币"), False, 130),
    ("skin_coupon", "皮肤券", ("皮肤道具", "券类", "皮肤券"), True, 200),
    ("skin_token", "皮肤兑换券", ("皮肤道具", "券类", "皮肤兑换券"), False, 210),
    ("skin_ticket", "皮肤票券", ("皮肤道具", "券类", "皮肤票券"), False, 220),
)

BUFF_FIELDS = {
    "yuhun_buff": "御魂加成",
    "awake_buff": "觉醒加成",
    "gold_buff": "金币加成",
    "exp_buff": "经验加成",
}

FIXED_ASSET_KEYS = frozenset(key for key, *_rest in ASSET_SPECS) | frozenset(BUFF_FIELDS)
