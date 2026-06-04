"""Local analysis rules that are not part of the remote CBG game config.

The official `game_auto_config.js` still supplies live catalogs such as heroes,
skins and yuhun names. This package keeps our product-level rules in one place:
display order, metric profiles, exclusions and summarization thresholds.

See `docs/CONFIGURATION_GUIDE.md` before adding new product rules. Prefer
extending these config modules over hard-coding rules in analyzers or React
components.
"""
