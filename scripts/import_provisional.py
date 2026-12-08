"""Import already-authorized development suggestions locally; never calls an LLM."""
import argparse
import json
from pathlib import Path

from scripts.annotate import Session
from src.annotation_assistance import import_proposals
from src.annotations import atomic_json, exclusive_session


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--permission-record", type=Path, required=True)
    args = parser.parse_args()
    if args.input.stat().st_size > 5_000_000 or args.permission_record.stat().st_size > 1_000_000:
        raise ValueError("IMPORT_TOO_LARGE")
    payload = json.loads(args.input.read_text(encoding="utf-8"))
    permission = json.loads(args.permission_record.read_text(encoding="utf-8"))
    config = argparse.Namespace(manifest=Path("results/private/partition_v1.json"),
        source=Path("loan-collection-conversational-data"), partition="development", reviewer=None)
    directory = Path("results/private/annotations/development")
    with exclusive_session(directory / "session.lock"):
        session = Session(config)
        updated = import_proposals(payload, permission, session.store, session.rows, session.calls, session.manifest)
        count = len(updated["annotations"]) - len(session.store["annotations"])
        atomic_json(session.path, updated)
    print(json.dumps({"imported_provisional": count, "human_reviews_created": 0}))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, TypeError, KeyError):
        raise SystemExit("Import rejected: check development IDs, permission/provenance, source hashes, schema and session lock. No private values logged.") from None
