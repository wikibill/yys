from __future__ import annotations

import re
from html.parser import HTMLParser
from typing import Any, Iterable

MAX_TEXT_NODES = 5000
MAX_JSON_SCALARS = 8000

DOMAIN_KEYWORDS = {
    "assets": (
        "goyu",
        "hunyu",
        "soul_jade",
        "money",
        "strength",
        "currency_",
        "lbscards",
        "yzg",
        "buff",
        "coupon",
        "card",
        "勾玉",
        "魂玉",
        "御札",
        "金币",
        "体力",
        "符咒",
        "结界卡",
        "太鼓",
        "斗鱼",
        "加成",
        "曜之阁",
    ),
    "heroes": ("hero", "heroes", "damo", "fragment", "式神", "SSR", "SP", "UR", "达摩", "碎片"),
    "skins": ("skin", "fengzidu", "皮肤", "典藏", "臻藏", "庭院", "召唤屋", "风姿度"),
    "yuhun": ("inventory", "equips", "yuhun", "boss_equips", "御魂", "一速", "头速度", "尾", "脚"),
    "hunlings": ("hunling", "契灵"),
    "frames": ("head_skin", "avatar", "frame", "头像框"),
    "honors": ("honor", "achieve", "徽章", "印记", "成就"),
    "yinyangshu": ("yinyangshu", "阴阳术", "晴明", "神乐", "源博雅", "八百比丘尼"),
    "overview": ("equip_name", "price", "server", "sign_days", "status", "desc_sumup", "账号", "价格", "签到"),
}


class _TextNodeParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.stack: list[str] = []
        self.nodes: list[dict[str, Any]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.stack.append(tag.lower())

    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()
        if tag in self.stack:
            while self.stack:
                current = self.stack.pop()
                if current == tag:
                    break

    def handle_data(self, data: str) -> None:
        text = _clean_text(data)
        if not text:
            return
        self.nodes.append(
            {
                "source": "html",
                "path": "/".join(self.stack),
                "text": text,
                "normalized": normalize_text(text),
            }
        )


def collect_html_text_nodes(html: str, *, limit: int = MAX_TEXT_NODES) -> list[dict[str, Any]]:
    parser = _TextNodeParser()
    parser.feed(html)
    return parser.nodes[:limit]


def collect_listing_text_nodes(listing_data: dict[str, Any], *, limit: int = MAX_TEXT_NODES) -> list[dict[str, Any]]:
    nodes: list[dict[str, Any]] = []
    other_info = listing_data.get("other_info") if isinstance(listing_data.get("other_info"), dict) else {}
    sources = [
        ("listing", listing_data),
        ("listing.equip_name", listing_data.get("equip_name")),
        ("listing.desc_sumup_short", listing_data.get("desc_sumup_short")),
        ("listing.highlights", listing_data.get("highlights")),
        ("other_info.desc_sumup", other_info.get("desc_sumup")),
        ("other_info.desc_sumup_short", other_info.get("desc_sumup_short")),
        ("other_info.basic_attrs", other_info.get("basic_attrs")),
        ("other_info.highlights", other_info.get("highlights")),
        ("other_info.top_heros", other_info.get("top_heros")),
        ("other_info.top_skins", other_info.get("top_skins")),
    ]
    for path, value in sources:
        nodes.extend(_value_text_nodes(value, path))
        if len(nodes) >= limit:
            return nodes[:limit]
    return _dedupe_nodes(nodes)[:limit]


def build_page_text_context(
    listing_data: dict[str, Any],
    equip_data: Any,
    *,
    html_nodes: Iterable[dict[str, Any]] | None = None,
    include_matches: bool = True,
) -> dict[str, Any]:
    nodes = _dedupe_nodes([*(html_nodes or []), *collect_listing_text_nodes(listing_data)])
    json_scalars = collect_json_scalars({"listing": listing_data, "equip_desc": equip_data}) if include_matches else []
    matches = match_text_nodes_to_json(nodes, json_scalars) if include_matches else []
    return {
        "node_count": len(nodes),
        "matched_node_count": len({match["node_index"] for match in matches}),
        "json_scalar_count": len(json_scalars),
        "nodes": [{"source": item["source"], "path": item["path"], "text": item["text"]} for item in nodes],
        "matches": matches,
        "domains": domain_summary(nodes, matches),
    }


def page_text_evidence(context: dict[str, Any], section: str | None = None, *, limit: int = 200) -> dict[str, Any]:
    nodes = context.get("nodes") if isinstance(context.get("nodes"), list) else []
    matches = context.get("matches") if isinstance(context.get("matches"), list) else []
    domains = context.get("domains") if isinstance(context.get("domains"), dict) else domain_summary(nodes, matches)
    selected_matches = []
    for match in matches:
        match_domains = _classify_match(match)
        if section and section not in match_domains:
            continue
        selected = dict(match)
        selected["domains"] = sorted(match_domains)
        selected_matches.append(selected)
        if len(selected_matches) >= limit:
            break
    selected_node_indexes = {match["node_index"] for match in selected_matches}
    selected_nodes = [
        {**node, "domains": sorted(_classify_node(node))}
        for index, node in enumerate(nodes)
        if (not section and index < limit) or index in selected_node_indexes or section in _classify_node(node)
    ][:limit]
    return {
        "schema_version": "page-text-evidence-v1",
        "section": section or "all",
        "node_count": context.get("node_count", len(nodes)),
        "matched_node_count": context.get("matched_node_count", 0),
        "json_scalar_count": context.get("json_scalar_count", 0),
        "domains": domains,
        "nodes": selected_nodes,
        "matches": selected_matches,
    }


def domain_summary(nodes: list[dict[str, Any]], matches: list[dict[str, Any]]) -> dict[str, dict[str, int]]:
    result: dict[str, dict[str, int]] = {}
    for node in nodes:
        for domain in _classify_node(node):
            entry = result.setdefault(domain, {"node_count": 0, "match_count": 0})
            entry["node_count"] += 1
    for match in matches:
        for domain in _classify_match(match):
            entry = result.setdefault(domain, {"node_count": 0, "match_count": 0})
            entry["match_count"] += 1
    return dict(sorted(result.items()))


def collect_json_scalars(value: Any, *, limit: int = MAX_JSON_SCALARS) -> list[dict[str, Any]]:
    scalars: list[dict[str, Any]] = []

    def walk(current: Any, path: str) -> None:
        if len(scalars) >= limit:
            return
        if isinstance(current, dict):
            for key, child in current.items():
                walk(child, f"{path}.{key}" if path else str(key))
        elif isinstance(current, list):
            for index, child in enumerate(current):
                walk(child, f"{path}[{index}]")
        elif current not in (None, ""):
            text = _clean_text(str(current))
            if text:
                scalars.append({"path": path, "value": current, "text": text, "normalized": normalize_text(text)})

    walk(value, "")
    return scalars


def match_text_nodes_to_json(
    nodes: list[dict[str, Any]],
    json_scalars: list[dict[str, Any]],
    *,
    max_matches: int = 800,
) -> list[dict[str, Any]]:
    matches: list[dict[str, Any]] = []
    by_path = {item["path"]: item for item in json_scalars}
    by_normalized = {
        item["normalized"]: item
        for item in json_scalars
        if len(item["normalized"]) >= 2 and not _looks_numeric(item["text"])
    }
    numeric_scalars = [item for item in json_scalars if _looks_numeric(item["text"])]
    text_scalars = [item for item in json_scalars if not _looks_numeric(item["text"]) and len(item["normalized"]) >= 2]
    for node_index, node in enumerate(nodes):
        normalized = node.get("normalized") or normalize_text(node.get("text") or "")
        direct = by_path.get(f"listing.{node.get('path')}")
        if direct:
            matches.append(_match(node_index, node, direct, "path_exact"))
        exact = by_normalized.get(normalized)
        if exact and exact is not direct:
            matches.append(_match(node_index, node, exact, "exact"))
        for scalar in text_scalars:
            if scalar is exact or scalar is direct:
                continue
            if scalar["normalized"] in normalized:
                matches.append(_match(node_index, node, scalar, "contains_text"))
                break
        if _looks_numeric(node.get("text") or ""):
            continue
        number_tokens = _number_tokens(node.get("text") or "")
        for scalar in numeric_scalars:
            if scalar is direct:
                continue
            if _numeric_scalar_matches_node(scalar, node.get("text") or "", number_tokens):
                matches.append(_match(node_index, node, scalar, "contains_number"))
                break
        if len(matches) >= max_matches:
            return matches[:max_matches]
    return _dedupe_matches(matches)[:max_matches]


def normalize_text(value: str) -> str:
    return re.sub(r"\s+", "", value).strip().lower()


def _value_text_nodes(value: Any, path: str) -> list[dict[str, Any]]:
    result: list[dict[str, Any]] = []
    if isinstance(value, str):
        text = _clean_text(value)
        if text:
            result.append({"source": "listing_data", "path": path, "text": text, "normalized": normalize_text(text)})
    elif isinstance(value, (int, float)):
        text = str(value)
        result.append({"source": "listing_data", "path": path, "text": text, "normalized": normalize_text(text)})
    elif isinstance(value, dict):
        for key, child in value.items():
            result.extend(_value_text_nodes(child, f"{path}.{key}"))
    elif isinstance(value, list):
        for index, child in enumerate(value):
            result.extend(_value_text_nodes(child, f"{path}[{index}]"))
    return result


def _clean_text(value: str) -> str:
    return re.sub(r"\s+", " ", value).strip()


def _looks_numeric(value: str) -> bool:
    return bool(re.fullmatch(r"[-+]?\d+(?:\.\d+)?", value.strip()))


def _number_tokens(value: str) -> set[str]:
    return set(re.findall(r"[-+]?\d+(?:\.\d+)?", value))


def _numeric_scalar_matches_node(scalar: dict[str, Any], node_text: str, number_tokens: set[str]) -> bool:
    if scalar["text"] not in number_tokens:
        return False
    path = scalar["path"].lower()
    if "sign_days" in path and "签到" in node_text:
        return True
    if "speed" in path and "速" in node_text:
        return True
    if "price" in path and ("价" in node_text or "¥" in node_text):
        return True
    if path.endswith((".count", "_count")) and ("数量" in node_text or "总数" in node_text):
        return True
    return False


def _match(node_index: int, node: dict[str, Any], scalar: dict[str, Any], kind: str) -> dict[str, Any]:
    return {
        "node_index": node_index,
        "node_text": node.get("text"),
        "node_path": node.get("path"),
        "json_path": scalar["path"],
        "json_value": scalar["value"],
        "kind": kind,
    }


def _classify_match(match: dict[str, Any]) -> set[str]:
    return _domains_from_text(
        " ".join(
            str(value)
            for value in (
                match.get("node_path"),
                match.get("node_text"),
                match.get("json_path"),
                match.get("json_value"),
            )
        )
    )


def _classify_node(node: dict[str, Any]) -> set[str]:
    return _domains_from_text(f"{node.get('path', '')} {node.get('text', '')}")


def _domains_from_text(text: str) -> set[str]:
    lowered = text.lower()
    domains = {
        domain
        for domain, keywords in DOMAIN_KEYWORDS.items()
        if any(keyword.lower() in lowered for keyword in keywords)
    }
    return domains or {"unclassified"}


def _dedupe_nodes(nodes: Iterable[dict[str, Any]]) -> list[dict[str, Any]]:
    result = []
    seen = set()
    for node in nodes:
        key = (node.get("source"), node.get("path"), normalize_text(str(node.get("text") or "")))
        if key in seen or not key[2]:
            continue
        seen.add(key)
        result.append(
            {
                "source": node.get("source") or "unknown",
                "path": node.get("path") or "",
                "text": str(node.get("text") or "").strip(),
                "normalized": normalize_text(str(node.get("text") or "")),
            }
        )
    return result


def _dedupe_matches(matches: Iterable[dict[str, Any]]) -> list[dict[str, Any]]:
    result = []
    seen = set()
    for match in matches:
        key = (match["node_index"], match["json_path"], match["kind"])
        if key in seen:
            continue
        seen.add(key)
        result.append(match)
    return result
