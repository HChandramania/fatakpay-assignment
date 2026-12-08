"""Freeze a label-blind partition; refuse to overwrite an existing freeze."""
from collections import Counter
import hashlib
import json
from pathlib import Path

from src.annotations import atomic_json
from src.partition import load_sources, make_partition, review_groups, validate_partition

PRIVATE = Path("results/private")
MANIFEST = PRIVATE / "partition_v1.json"
POLICY = Path("docs/ANNOTATION_GUIDELINES.md")
SOURCE = Path("loan-collection-conversational-data")


def main() -> None:
    records = json.loads((PRIVATE / "inventory.json").read_text(encoding="utf-8"))
    calls = load_sources(SOURCE, records)
    policy_hash = hashlib.sha256(POLICY.read_bytes()).hexdigest()
    if MANIFEST.exists():
        manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
        validate_partition(manifest)
        if manifest["policy_sha256"] != policy_hash:
            raise ValueError("FROZEN_POLICY_CHANGED_REQUIRES_EXPLICIT_VERSIONED_REVIEW")
        if sorted((r["call_id"], r["sha256"]) for r in records) != sorted((r["call_id"], r["sha256"]) for r in manifest["records"]):
            raise ValueError("FROZEN_CORPUS_CHANGED")
        print("Existing freeze verified; no files overwritten.")
    else:
        groups, summary, pairs = review_groups([calls[r["call_id"]] for r in records])
        manifest = make_partition(records, groups, policy_hash)
        atomic_json(PRIVATE / "group_validation_v1.json", {"summary": summary, "pairs": pairs})
        # Exclusive creation prevents silently replacing a freeze from another process.
        with MANIFEST.open("x", encoding="utf-8") as stream:
            json.dump(manifest, stream, indent=2)
        print(json.dumps(summary, indent=2))
    sizes = Counter(r["partition"] for r in manifest["records"])
    group_counts = {part: len({r["group_id"] for r in manifest["records"] if r["partition"] == part}) for part in sizes}
    print(json.dumps({"partition_calls": sizes, "partition_groups": group_counts,
                      "annotations_created": 0, "source_hashes_verified": len(calls)}, indent=2))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, KeyError):
        raise SystemExit("Preparation failed: check local source inventory, frozen policy and manifest; no private values logged.") from None
