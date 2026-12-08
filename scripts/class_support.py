"""Print privacy-safe development support only; never reads test conversations/labels."""
import argparse
import json
from pathlib import Path

from scripts.annotate import Session
from src.annotations import atomic_json
from src.class_support import support_report


def main() -> None:
    args = argparse.Namespace(manifest=Path("results/private/partition_v1.json"),
        source=Path("loan-collection-conversational-data"), partition="development", reviewer=None)
    session = Session(args)
    report = support_report(session.store["annotations"], session.rows, session.calls, session.manifest)
    atomic_json(Path("results/private/development_class_support.json"), report)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, KeyError, TypeError):
        raise SystemExit("Development support report failed validation; no private values logged.") from None
