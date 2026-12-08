"""Local structural audit; never returns transcript text in diagnostics."""
from __future__ import annotations

import math
from collections import Counter
from typing import Any


def validate_call(value: Any) -> dict[str, int]:
    """Count structural problems without changing utterance order or values."""
    issues: Counter[str] = Counter()
    if not isinstance(value, list):
        return {"root_not_array": 1}
    if not value:
        issues["empty_call"] += 1
    previous_start = -1.0
    previous_end = -1.0
    for row in value:
        if not isinstance(row, dict):
            issues["utterance_not_object"] += 1
            continue
        required = {"speaker", "text", "stime", "etime"}
        issues["missing_fields"] += len(required - row.keys())
        issues["extra_fields"] += len(row.keys() - required)
        if row.get("speaker") not in ("Agent", "Customer"):
            issues["invalid_speaker"] += 1
        text = row.get("text")
        if not isinstance(text, str):
            issues["invalid_text"] += 1
        elif not text.strip():
            issues["empty_text"] += 1
        times = [row.get(k) for k in ("stime", "etime")]
        if not all(type(t) in (int, float) and math.isfinite(t) and t >= 0 for t in times):
            issues["invalid_timestamp"] += 1
            continue
        start, end = times
        if end < start:
            issues["end_before_start"] += 1
        if end == start:
            issues["zero_duration"] += 1
        if start < previous_start:
            issues["out_of_order"] += 1
        if start < previous_end:
            issues["overlap"] += 1
        if start == previous_start:
            issues["same_start"] += 1
        previous_start = start
        previous_end = max(previous_end, end)
    return {k: v for k, v in issues.items() if v}
