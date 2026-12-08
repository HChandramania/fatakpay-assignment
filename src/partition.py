"""Label-blind similarity review and deterministic whole-group partitioning."""
from __future__ import annotations

from collections import Counter
from difflib import SequenceMatcher
import hashlib
import itertools
import json
from pathlib import Path
import re
import unicodedata

from src.audit import validate_call

GROUPING_VERSION = "similarity-v1"
SEED = 20261207


def digest(value: object) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
                                     separators=(",", ":")).encode()).hexdigest()


def normalize(rows: list[dict]) -> str:
    return " ".join(unicodedata.normalize("NFKC", " ".join(r["text"] for r in rows)).casefold().split())


def similarity(a: str, b: str) -> float:
    return SequenceMatcher(None, a, b, autojunk=False).ratio()


def connected_groups(size: int, edges: list[tuple[int, int]]) -> list[list[int]]:
    parent = list(range(size))
    def find(i: int) -> int:
        while parent[i] != i:
            i = parent[i]
        return i
    for i, j in edges:
        parent[find(j)] = find(i)
    groups: dict[int, list[int]] = {}
    for i in range(size):
        groups.setdefault(find(i), []).append(i)
    return list(groups.values())


def load_sources(source: Path, inventory: list[dict]) -> dict[str, list[dict]]:
    """Fail closed on changed, missing, added or invalid source calls."""
    actual = {p.relative_to(source).as_posix() for p in source.rglob("*.json")}
    expected = {Path(r["source"]).as_posix() for r in inventory}
    if actual != expected or len({r["call_id"] for r in inventory}) != len(inventory):
        raise ValueError("SOURCE_INVENTORY_MISMATCH")
    calls = {}
    for record in inventory:
        original = source / record["source"]
        path = original.resolve()
        if not path.is_relative_to(source.resolve()) or original.is_symlink():
            raise ValueError("UNSAFE_SOURCE_PATH")
        raw = path.read_bytes()
        if hashlib.sha256(raw).hexdigest() != record["sha256"]:
            raise ValueError("SOURCE_HASH_MISMATCH")
        call = json.loads(raw.decode("utf-8-sig"))
        if validate_call(call):
            raise ValueError("INVALID_SOURCE_SCHEMA")
        calls[record["call_id"]] = call
    return calls


def review_groups(calls: list[list[dict]]) -> tuple[list[list[int]], dict, list[dict]]:
    """Retain Phase 0 edges; assess opening-turn, numeric and chaining sensitivity."""
    full = [normalize(c) for c in calls]
    body = [normalize(c[2:]) for c in calls]
    numeric = [re.sub(r"\d+", "<number>", s) for s in full]
    edges, pairs = [], []
    for i, j in itertools.combinations(range(len(calls)), 2):
        a, b = full[i], full[j]
        score = similarity(a, b)
        edge = bool(a and b and min(len(a), len(b)) / max(len(a), len(b)) >= .9 and score >= .9)
        # Exact speaker/text match is also an edge (timestamps intentionally excluded).
        exact = [(r["speaker"], normalize([r])) for r in calls[i]] == [(r["speaker"], normalize([r])) for r in calls[j]]
        if edge or exact:
            edges.append((i, j))
        pairs.append({"i": i, "j": j, "full": score,
                      "body": similarity(body[i], body[j]),
                      "numeric": similarity(numeric[i], numeric[j]), "edge": edge or exact})
    groups = connected_groups(len(calls), edges)
    membership = {i: g for g, group in enumerate(groups) for i in group}
    within = [p for p in pairs if membership[p["i"]] == membership[p["j"]]]
    cross = [p for p in pairs if membership[p["i"]] != membership[p["j"]]]
    frequency = Counter((r["speaker"], normalize([r])) for c in calls for r in c)
    summary = {
        "version": GROUPING_VERSION, "pair_count": len(pairs), "edge_count": len(edges),
        "group_count": len(groups), "group_sizes": sorted(map(len, groups), reverse=True),
        "edges_body_below_0_90": sum(p["edge"] and p["body"] < .9 for p in pairs),
        "edges_body_below_0_80": sum(p["edge"] and p["body"] < .8 for p in pairs),
        "within_group_pairs_below_0_90": sum(p["full"] < .9 for p in within),
        "minimum_within_group_similarity": min((p["full"] for p in within), default=None),
        "maximum_cross_group_similarity": max((p["full"] for p in cross), default=None),
        "cross_group_numeric_ge_0_90": sum(p["numeric"] >= .9 for p in cross),
        "cross_group_body_ge_0_90": sum(p["body"] >= .9 for p in cross),
        "repeated_exact_utterance_types": sum(v > 1 for v in frequency.values()),
        "maximum_utterance_repetitions": max(frequency.values(), default=0),
    }
    return groups, summary, pairs


def make_partition(records: list[dict], groups: list[list[int]], policy_hash: str,
                   target: int = 20, seed: int = SEED) -> dict:
    """Subset-sum by call count; deterministic, label-blind tie breaking."""
    if sorted(i for group in groups for i in group) != list(range(len(records))):
        raise ValueError("GROUP_COVERAGE_INVALID")
    group_ids = [digest(sorted(records[i]["sha256"] for i in g)) for g in groups]
    order = sorted(range(len(groups)), key=lambda g: digest([seed, group_ids[g]]))
    possibilities: dict[tuple[int, int], tuple[int, ...]] = {(0, 0): ()}
    for rank, g in enumerate(order):
        for (count, n_groups), chosen in list(possibilities.items()):
            key = count + len(groups[g]), n_groups + 1
            candidate = chosen + (rank,)
            if key not in possibilities or candidate < possibilities[key]:
                possibilities[key] = candidate
    eligible = [(key, choice) for key, choice in possibilities.items() if 0 < key[0] < len(records)]
    if not eligible:
        raise ValueError("INSUFFICIENT_INDEPENDENT_GROUPS")
    _, ranks = min(eligible, key=lambda item: (abs(item[0][0] - target),
                    abs(item[0][1] - max(1, round(len(groups) * .2))), item[1]))
    heldout = {order[r] for r in ranks}
    rows = []
    for g, indexes in enumerate(groups):
        for i in indexes:
            rows.append(dict(records[i], group_id=group_ids[g],
                             partition="test" if g in heldout else "development"))
    manifest = {"version": 1, "grouping_version": GROUPING_VERSION, "seed": seed,
                "grouping_code_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                "target_test_calls": target, "policy_sha256": policy_hash,
                "records": sorted(rows, key=lambda r: r["call_id"])}
    manifest["fingerprint"] = digest(manifest)
    validate_partition(manifest)
    return manifest


def validate_partition(manifest: dict) -> None:
    unsigned = {k: v for k, v in manifest.items() if k != "fingerprint"}
    if manifest.get("fingerprint") != digest(unsigned):
        raise ValueError("MANIFEST_FINGERPRINT_MISMATCH")
    rows = manifest["records"]
    if len({r["call_id"] for r in rows}) != len(rows):
        raise ValueError("PARTITION_CALL_OVERLAP")
    groups: dict[str, set[str]] = {}
    for row in rows:
        if row["partition"] not in ("development", "test"):
            raise ValueError("PARTITION_INVALID")
        groups.setdefault(row["group_id"], set()).add(row["partition"])
    if any(len(p) != 1 for p in groups.values()):
        raise ValueError("PARTITION_GROUP_OVERLAP")
    if {r["partition"] for r in rows} != {"development", "test"}:
        raise ValueError("PARTITION_EMPTY")
