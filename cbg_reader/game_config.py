from __future__ import annotations

import json
from functools import lru_cache
from typing import Any
from urllib.request import Request, urlopen

GAME_CONFIG_URL = "https://cbg-yys.res.netease.com/js/game_auto_config.js"
GAME_CONFIG_PREFIX = "var CBG_GAME_CONFIG="
MAX_GAME_CONFIG_BYTES = 1024 * 1024


def parse_game_config_js(text: str) -> dict[str, Any]:
    payload = text.strip()
    if not payload.startswith(GAME_CONFIG_PREFIX):
        raise ValueError("game_auto_config.js format is invalid")
    payload = payload[len(GAME_CONFIG_PREFIX) :].strip()
    if payload.endswith(";"):
        payload = payload[:-1]
    data = json.loads(payload)
    if not isinstance(data, dict):
        raise ValueError("CBG_GAME_CONFIG must be an object")
    return data


@lru_cache(maxsize=1)
def load_game_config() -> dict[str, Any]:
    request = Request(
        GAME_CONFIG_URL,
        headers={
            "User-Agent": "Mozilla/5.0 CbgPublicListingReader/1.0",
            "Accept": "application/javascript,text/javascript",
        },
    )
    with urlopen(request, timeout=15) as response:
        body = response.read(MAX_GAME_CONFIG_BYTES + 1)
    if len(body) > MAX_GAME_CONFIG_BYTES:
        raise ValueError("game_auto_config.js is too large")
    return parse_game_config_js(body.decode("utf-8"))
