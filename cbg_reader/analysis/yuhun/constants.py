POSITION_NAMES = {position: f"{position}\u53f7\u4f4d" for position in range(1, 7)}
RAW_ATTR_NAMES = {
    "attackAdditionVal": "\u653b\u51fb",
    "maxHpAdditionVal": "\u751f\u547d",
    "defenseAdditionVal": "\u9632\u5fa1",
    "speedAdditionVal": "\u901f\u5ea6",
    "critRateAdditionVal": "\u66b4\u51fb",
    "critPowerAdditionVal": "\u66b4\u51fb\u4f24\u5bb3",
    "debuffEnhance": "\u6548\u679c\u547d\u4e2d",
    "debuffResist": "\u6548\u679c\u62b5\u6297",
    "attackAdditionRate": "\u653b\u51fb\u52a0\u6210",
    "maxHpAdditionRate": "\u751f\u547d\u52a0\u6210",
    "defenseAdditionRate": "\u9632\u5fa1\u52a0\u6210",
}
RAW_ATTR_ROLL_BASE = {
    "attackAdditionVal": 27.0,
    "maxHpAdditionVal": 114.0,
    "defenseAdditionVal": 5.0,
    "speedAdditionVal": 3.0,
    "critRateAdditionVal": 3.0,
    "critPowerAdditionVal": 4.0,
    "debuffEnhance": 4.0,
    "debuffResist": 4.0,
    "attackAdditionRate": 3.0,
    "maxHpAdditionRate": 3.0,
    "defenseAdditionRate": 3.0,
}
PERCENT_RAW_ATTR_CODES = {
    "critRateAdditionVal",
    "critPowerAdditionVal",
    "debuffEnhance",
    "debuffResist",
    "attackAdditionRate",
    "maxHpAdditionRate",
    "defenseAdditionRate",
}
FIXED_POSITION_MAIN_ATTRIBUTES = {1: "\u653b\u51fb", 3: "\u9632\u5fa1", 5: "\u751f\u547d"}
LANDMARK_SPECS = (
    ("head", "\u5934", 2, "\u901f\u5ea6", "official_highlight_inferred"),
    ("tail", "\u5c3e", 4, "\u6548\u679c\u547d\u4e2d", "official_highlight_inferred"),
    ("foot", "\u811a", 4, "\u6548\u679c\u62b5\u6297", "custom_extension"),
)
LANDMARK_MIN_SPEED_ROLL_COUNT = 6
SPEED_ATTRIBUTE = "\u901f\u5ea6"
SPEED_TIER_COUNT = 3
SPEED_POSITIONS = (1, 2, 3, 4, 5, 6)
