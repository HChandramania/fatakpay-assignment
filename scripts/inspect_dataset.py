"""Read every JSON locally; write aggregate report and ignored inventory only.

Usage: python -m scripts.inspect_dataset --source DIRECTORY
No archive extraction, network calls, labels, or detection engines.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from difflib import SequenceMatcher
import hashlib
import json
import math
from pathlib import Path
import re
import statistics
import unicodedata

from src.audit import validate_call


def quantiles(values: list[int | float]) -> dict[str, float]:
    if not values:
        return {}
    ordered = sorted(values)
    return {"min": ordered[0], "median": statistics.median(ordered),
            "p95": ordered[max(0, math.ceil(.95 * len(ordered)) - 1)], "max": ordered[-1]}


def audit(source: Path, output: Path) -> dict:
    files = sorted(source.rglob("*.json"))
    counts: Counter = Counter()
    speakers: Counter = Counter()
    issue_calls: Counter = Counter()
    issue_events: Counter = Counter()
    scripts: Counter = Counter()
    cues: Counter = Counter()
    sizes, lengths, durations, chars, words = [], [], [], [], []
    inventory, signatures = [], []
    byte_groups, normalized_groups, ids = defaultdict(list), defaultdict(list), Counter()
    # Heuristics indicate categories only, never verification or violation labels.
    patterns = {
        "email_like": r"\b[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}\b",
        "long_digit_sequence": r"(?<!\d)\d(?:[ -]?\d){9,15}(?!\d)",
        "identity_context": r"\b(?:dob|date of birth|aadhaar|aadhar|ssn|address|customer id|account number)\b",
        "financial_context": r"\b(?:balance|loan|emi|payment|outstanding|account|rupees|inr)\b|[₹$]",
        "name_context": r"\b(?:my name|your name|speaking with|mr\.?|mrs\.?)\b",
    }
    for path in files:
        raw = path.read_bytes()
        digest = hashlib.sha256(raw).hexdigest()
        ids[path.stem] += 1
        byte_groups[digest].append(len(inventory))
        record = {"source": str(path.relative_to(source)), "call_id": path.stem, "sha256": digest}
        try:
            duplicate_keys = []
            def object_pairs(pairs):
                obj = {}
                for key, value in pairs:
                    if key in obj:
                        duplicate_keys.append(True)
                    obj[key] = value
                return obj
            data = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=object_pairs)
            issues = validate_call(data)
            if duplicate_keys:
                issues["duplicate_json_keys"] = len(duplicate_keys)
        except (ValueError, UnicodeError, RecursionError):
            data, issues = None, {"json_parse_error": 1}
        record["issues"] = issues
        issue_calls.update(issues.keys())
        issue_events.update(issues)
        fatal = set(issues) - {"overlap", "out_of_order", "same_start", "zero_duration", "extra_fields"}
        record["schema_valid"] = not fatal
        counts["schema_valid_calls" if not fatal else "invalid_calls"] += 1
        sizes.append(len(raw))
        if isinstance(data, list):
            lengths.append(len(data))
            texts = [r["text"] for r in data if isinstance(r, dict) and isinstance(r.get("text"), str)]
            joined = " ".join(texts)
            for row in data:
                if isinstance(row, dict) and row.get("speaker") in ("Agent", "Customer"):
                    speakers[row["speaker"]] += 1
            if len({r.get("speaker") for r in data if isinstance(r, dict) and isinstance(r.get("speaker"), str)}) < 2:
                counts["calls_missing_both_roles"] += 1
            chars.extend(map(len, texts))
            words.extend(len(t.split()) for t in texts)
            normalized = " ".join(unicodedata.normalize("NFKC", joined).casefold().split())
            # Preserve speaker sequence in exact normalized fingerprints.
            signature = json.dumps([(r.get("speaker"), " ".join(unicodedata.normalize("NFKC", r.get("text", "")).casefold().split())) for r in data if isinstance(r, dict) and isinstance(r.get("text"), str)], ensure_ascii=False)
            normalized_groups[hashlib.sha256(signature.encode()).hexdigest()].append(len(inventory))
            signatures.append((len(inventory), normalized))
            ends = [r["etime"] for r in data if isinstance(r, dict) and type(r.get("etime")) in (int, float) and 0 <= r["etime"] < float("inf")]
            starts = [r["stime"] for r in data if isinstance(r, dict) and type(r.get("stime")) in (int, float) and 0 <= r["stime"] < float("inf")]
            if ends and starts:
                durations.append(max(ends) - min(starts))
            scripts["calls_with_devanagari"] += bool(re.search(r"[\u0900-\u097f]", joined))
            scripts["calls_with_latin"] += bool(re.search(r"[A-Za-z]", joined))
            scripts["calls_with_other_letters"] += any(c.isalpha() and not ('LATIN' in unicodedata.name(c, '') or '\u0900' <= c <= '\u097f') for c in joined)
            cues["romanized_hindi_candidate"] += bool(re.search(r"\b(?:hai|hain|aap|nahi|nahin|kya|mera|mujhe|karna|paisa|paise)\b", normalized))
            for key, pattern in patterns.items():
                cues[key] += bool(re.search(pattern, joined, re.I))
        inventory.append(record)
    parent = list(range(len(files)))
    def find(i):
        while parent[i] != i:
            i = parent[i]
        return i
    pairs = 0
    for offset, (i, a) in enumerate(signatures):
        for j, b in signatures[offset + 1:]:
            if a and b and min(len(a), len(b)) / max(len(a), len(b)) >= .9 and SequenceMatcher(None, a, b, autojunk=False).ratio() >= .9:
                parent[find(j)] = find(i)
                pairs += 1
    for group in normalized_groups.values():
        for i in group[1:]:
            parent[find(i)] = find(group[0])
    groups = Counter(find(i) for i in range(len(files)))
    for i, record in enumerate(inventory):
        record["duplicate_group"] = find(i)
    output.mkdir(parents=True, exist_ok=True)
    (output / "inventory.json").write_text(json.dumps(inventory, indent=2), encoding="utf-8")
    summary = {"files": len(files), "non_json_files": sum(p.is_file() and p.suffix.lower() != '.json' for p in source.rglob('*')),
        "counts": dict(counts), "utterances": sum(lengths), "speakers": dict(speakers),
        "issues_by_call": dict(issue_calls), "issue_events": dict(issue_events),
        "call_utterances": quantiles(lengths), "utterance_characters": quantiles(chars), "utterance_whitespace_tokens": quantiles(words),
        "call_span_seconds": quantiles(durations), "file_bytes": quantiles(sizes), "script_indicators": dict(scripts), "potential_sensitive_and_language_cues_calls": dict(cues),
        "duplicate_id_count": sum(v - 1 for v in ids.values()), "byte_duplicate_groups": sum(len(g) > 1 for g in byte_groups.values()),
        "normalized_duplicate_groups": sum(len(g) > 1 for g in normalized_groups.values()), "near_duplicate_pairs_threshold_0_90": pairs,
        "group_count": len(groups), "multi_call_groups": sum(v > 1 for v in groups.values()),
        "corpus_sha256": hashlib.sha256(''.join(sorted(r['sha256'] for r in inventory)).encode()).hexdigest()}
    (output / "audit_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, required=True)
    args = parser.parse_args()
    if not args.source.is_dir():
        parser.error("source must be an existing local directory")
    print(json.dumps(audit(args.source, Path("results/private")), indent=2))
