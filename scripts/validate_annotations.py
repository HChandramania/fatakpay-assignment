"""Aggregate-only coverage/validation gate across both private partitions."""
import argparse
import hashlib
import json
from pathlib import Path

from scripts.annotate import load_sources_partition
from src.annotations import coverage, read_store, validate_batch
from src.partition import validate_partition


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--require-complete", action="store_true")
    parser.add_argument("--partition", choices=("development", "test", "all"), default="all")
    args = parser.parse_args()
    manifest = json.loads(Path("results/private/partition_v1.json").read_text(encoding="utf-8"))
    validate_partition(manifest)
    if hashlib.sha256(Path("docs/ANNOTATION_GUIDELINES.md").read_bytes()).hexdigest() != manifest["policy_sha256"]:
        raise ValueError("POLICY_HASH_MISMATCH")
    failed = False
    for partition in ("development", "test"):
        if args.partition != "all" and args.partition != partition:
            continue
        rows = [r for r in manifest["records"] if r["partition"] == partition]
        calls = load_sources_partition(Path("loan-collection-conversational-data"), rows)
        store = read_store(Path("results/private/annotations") / partition / "session.json", manifest, partition)
        errors = validate_batch(store["annotations"], rows, calls, manifest, args.require_complete)
        print(json.dumps({"partition": partition, **coverage(store["annotations"], rows), "errors": errors}))
        failed |= bool(errors)
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, TypeError, KeyError):
        raise SystemExit("Annotation validation failed; check local freeze/source/store without publishing records.") from None
