"""Development-only support summaries. Provisional/missing data are never gold negatives."""
from __future__ import annotations

from collections import Counter

from src.annotations import ENDPOINTS, validate_batch


def provenance(record: dict | None) -> str:
    if record is None:
        return "missing"
    if record["status"] == "complete":
        return "reviewed_manual" if record["origin"] == "human_manual" else "reviewed_assisted"
    if record["origin"] == "ai_provisional":
        return "ai_provisional"
    if record.get("assistance", {}).get("decision") == "rejected":
        return "rejected_draft"
    return "human_draft" if record["origin"] != "unreviewed" else "unreviewed_draft"


def support_report(records: dict[str, dict], rows: list[dict], calls: dict[str, list[dict]], manifest: dict) -> dict:
    if any(r["partition"] != "development" for r in rows):
        raise ValueError("DEVELOPMENT_SUPPORT_ONLY")
    errors = validate_batch(records, rows, calls, manifest)
    if errors:
        raise ValueError(",".join(errors))
    strata = ("missing", "ai_provisional", "human_draft", "unreviewed_draft", "rejected_draft", "reviewed_manual", "reviewed_assisted")
    counts = Counter(provenance(records.get(r["call_id"])) for r in rows)
    endpoints = {}
    for endpoint in ENDPOINTS:
        by_origin = {s: Counter() for s in strata}
        pos, neg = set(), set()
        for row in rows:
            record = records.get(row["call_id"])
            origin = provenance(record)
            label = record["labels"][endpoint] if record else "unlabeled"
            by_origin[origin][label] += 1
            if origin.startswith("reviewed_") and label in ("present", "absent"):
                (pos if label == "present" else neg).add(row["group_id"])
        reviewed = [a for a in records.values() if a["status"] == "complete"]
        endpoints[endpoint] = {
            "reviewed_positive_calls": sum(a["labels"][endpoint] == "present" for a in reviewed),
            "reviewed_negative_calls": sum(a["labels"][endpoint] == "absent" for a in reviewed),
            "reviewed_ambiguous_calls": sum(a["labels"][endpoint] == "ambiguous" for a in reviewed),
            "reviewed_groups_with_positive": len(pos), "reviewed_groups_with_negative": len(neg),
            "labels_by_provenance": {s: {v: by_origin[s][v] for v in ("present", "absent", "ambiguous", "unlabeled")} for s in strata},
        }
    events = {}
    for event in ("verification_request", "verification_completion", "financial_disclosure"):
        count = Counter()
        pos_groups, neg_groups = set(), set()
        by_origin = {s: Counter() for s in strata}
        for row in rows:
            record = records.get(row["call_id"])
            origin = provenance(record)
            if not record or record["status"] != "complete":
                count["unreviewed_calls"] += 1
                if record:
                    count["unreviewed_selected_events"] += len(record["events"][event])
                continue
            if record["events"]["ambiguous"] or record["labels"]["privacy_violation"] == "ambiguous":
                count["excluded_ambiguous_reviewed_calls"] += 1
                continue
            n = len(record["events"][event])
            eligible = sum(u["speaker"] == "Agent" for u in calls[row["call_id"]])
            count["reviewed_positive_utterances"] += n
            count["reviewed_negative_utterances"] += eligible - n
            key = "reviewed_positive_calls" if n else "reviewed_negative_calls"
            count[key] += 1
            by_origin[origin][key] += 1
            (pos_groups if n else neg_groups).add(row["group_id"])
        fields = ("reviewed_positive_calls", "reviewed_negative_calls", "reviewed_positive_utterances",
                  "reviewed_negative_utterances", "excluded_ambiguous_reviewed_calls", "unreviewed_calls", "unreviewed_selected_events")
        events[event] = {**{k: count[k] for k in fields}, "reviewed_groups_with_positive": len(pos_groups),
                         "reviewed_groups_with_negative": len(neg_groups),
                         "reviewed_call_support_by_provenance": {s: dict(c) for s, c in by_origin.items() if c}}
    return {"partition": "development", "expected_calls": len(rows), "groups": len({r["group_id"] for r in rows}),
            "coverage_by_provenance": {s: counts[s] for s in strata},
            "reviewed_calls": counts["reviewed_manual"] + counts["reviewed_assisted"],
            "incomplete_calls": len(rows) - counts["reviewed_manual"] - counts["reviewed_assisted"],
            "reviewed_support_available": bool(counts["reviewed_manual"] + counts["reviewed_assisted"]),
            "endpoints": endpoints, "events": events}
