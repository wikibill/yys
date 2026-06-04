from __future__ import annotations

from collections import Counter
from typing import Any, Iterable


def as_int(value: Any) -> int:
    try:
        return int(value or 0)
    except (TypeError, ValueError):
        return 0


def counter_dict(values: Iterable[Any]) -> dict[str, int]:
    normalized = [str(value) for value in values if value not in (None, "")]
    return dict(Counter(normalized).most_common())
