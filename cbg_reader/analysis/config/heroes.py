from __future__ import annotations

RARITY_NAMES = {1: "N", 2: "R", 3: "SR", 4: "SSR", 5: "SP", 6: "UR"}
GALLERY_RARITIES = ("ur", "sp", "ssr")
FRAGMENT_REQUIREMENTS = {1: 25, 2: 30, 3: 40, 4: 50, 5: 60, 6: 60}
DAMO_NAMES = {
    "410": "招福达摩",
    "411": "御行达摩",
    "412": "奉为达摩",
    "413": "大吉达摩",
}
UNCOLLECTED_TICKET_PATTERNS = (
    ("500天未收录", ("500", "未收录")),
    ("999天未收录", ("999", "未收录")),
    ("SSR/SP未收录", ("ssr", "sp", "未收录")),
)
COUNT_KEYS = ("count", "num", "amount", "value", "total")

