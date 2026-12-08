"""Offline browser annotation interface, bound only to loopback; no external services."""
from __future__ import annotations

import argparse
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import re
import threading

from src.annotations import (ENDPOINTS, LABELS, atomic_json, blank_record, coverage,
    exclusive_session, export_batch, now, read_store, validate_annotation, validate_batch)
from src.partition import validate_partition
from src.annotation_assistance import add_review_history

ALIASES = dict(zip(("ap", "cp", "pv"), ENDPOINTS))
EVENT_ALIASES = {"vr": "verification_request", "response": "verification_response",
                 "fd": "financial_disclosure", "amb": "ambiguous"}


def parse_ids(value: str) -> list[int]:
    if value.strip() == "-":
        return []
    if not re.fullmatch(r"\d+(?:,\d+)*", value.strip()):
        raise ValueError("IDS_EXPECT_COMMA_SEPARATED_INTEGERS")
    return [int(i) for i in value.strip().split(",")]


def edit(record: dict, command: str, reviewer: str) -> dict:
    """Pure command interpreter; caller validates and autosaves the result."""
    parts = command.strip().split(maxsplit=1)
    if not parts:
        raise ValueError("EMPTY_COMMAND")
    key, value = parts[0], parts[1] if len(parts) > 1 else ""
    result = deepcopy(record)
    result.update(status="draft", owner_reviewed=False, reviewed_at=None,
                  all_utterances_reviewed=False, origin="human_manual", reviewer=reviewer, updated_at=now())
    if key in ALIASES:
        label, *ids = value.split(maxsplit=1)
        if label not in LABELS:
            raise ValueError("LABEL_INVALID")
        result["labels"][ALIASES[key]] = label
        result["evidence"][ALIASES[key]] = parse_ids(ids[0]) if ids else []
    elif key in EVENT_ALIASES:
        result["events"][EVENT_ALIASES[key]] = parse_ids(value)
    elif key == "vc":
        if value == "-":
            result["events"]["verification_completion"] = []
        else:
            values = value.split()
            if len(values) != 3 or any(not v.isdecimal() for v in values):
                raise ValueError("COMPLETION_EXPECTS_THREE_IDS")
            q, r, c = map(int, values)
            result["events"]["verification_completion"].append(dict(request_id=q, response_id=r, completion_id=c))
            for event, index in (("verification_request", q), ("verification_response", r)):
                if index not in result["events"][event]:
                    result["events"][event].append(index)
    elif key == "notes":
        result["notes"] = "" if value == "-" else value
    elif key == "complete" and not value:
        result.update(status="complete", owner_reviewed=True,
                      all_utterances_reviewed=True, reviewed_at=now())
    else:
        raise ValueError("UNKNOWN_EDIT_COMMAND")
    return result


class Session:
    """Local single-reviewer controller; every valid edit is atomically saved."""
    def __init__(self, args: argparse.Namespace):
        self.args = args
        self.manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
        validate_partition(self.manifest)
        if hashlib.sha256(Path("docs/ANNOTATION_GUIDELINES.md").read_bytes()).hexdigest() != self.manifest["policy_sha256"]:
            raise ValueError("FROZEN_POLICY_HASH_MISMATCH")
        self.rows = [r for r in self.manifest["records"] if r["partition"] == args.partition]
        self.calls = load_sources_partition(args.source, self.rows)
        self.directory = Path("results/private/annotations") / args.partition
        self.path = self.directory / "session.json"
        self.store = read_store(self.path, self.manifest, args.partition)
        errors = validate_batch(self.store["annotations"], self.rows, self.calls, self.manifest)
        if errors:
            raise ValueError(",".join(errors))
        self.lock = threading.Lock()
        self.filter_mode = "all"

    def matching_positions(self, mode: str | None = None) -> list[int]:
        mode = mode or self.filter_mode
        result = []
        for index, row in enumerate(self.rows):
            record = self.store["annotations"].get(row["call_id"], {})
            if (mode == "all" or (mode == "unreviewed" and record.get("status") != "complete")
                    or (mode == "ambiguous" and ("ambiguous" in record.get("labels", {}).values()
                        or record.get("events", {}).get("ambiguous")))):
                result.append(index)
        return result

    def state(self) -> dict:
        position = min(self.store["position"], len(self.rows) - 1)
        row = self.rows[position]
        record = self.store["annotations"].get(row["call_id"], blank_record(row, self.manifest))
        return {"position": position, "total": len(self.rows), "record": deepcopy(record),
                "call": self.calls[row["call_id"]], "filter_mode": self.filter_mode,
                "filter_matches": len(self.matching_positions()), "coverage": coverage(self.store["annotations"], self.rows)}

    def action(self, payload: dict) -> dict:
        with self.lock:
            previous_store = deepcopy(self.store)
            state = self.state()
            position = state["position"]
            action = payload.get("action")
            if action in ("save", "complete", "accept", "reject"):
                assisted = "assistance" in state["record"]
                if action in ("accept", "reject") and (not assisted or self.rows[position]["partition"] != "development"):
                    raise ValueError("PROVISIONAL_DEVELOPMENT_ACTION_ONLY")
                if action in ("complete", "accept") and payload.get("attest") is not True:
                    raise ValueError("HUMAN_ATTESTATION_REQUIRED")
                row = self.rows[position]
                load_sources_partition(self.args.source, [row])
                changed = deepcopy(state["record"])
                if action == "reject":
                    blank = blank_record(row, self.manifest)
                    for field in ("labels", "evidence", "events", "notes"):
                        changed[field] = blank[field]
                else:
                    for field in ("labels", "evidence", "events", "notes"):
                        changed[field] = deepcopy(payload[field])
                changed.update(status="draft", owner_reviewed=False, reviewed_at=None,
                    all_utterances_reviewed=False, origin="human_manual", reviewer=self.args.reviewer, updated_at=now())
                if action in ("complete", "accept"):
                    changed = edit(changed, "complete", self.args.reviewer)
                add_review_history(state["record"], changed, action, self.args.reviewer)
                errors = validate_annotation(changed, row, self.calls[row["call_id"]], self.manifest)
                if errors:
                    raise ValueError(",".join(errors))
                self.store["annotations"][row["call_id"]] = changed
            elif action in ("next", "prev", "goto", "resume", "filter_unreviewed", "filter_ambiguous", "filter_all"):
                if action.startswith("filter_"):
                    mode = action.removeprefix("filter_")
                    candidates = self.matching_positions(mode)
                    if not candidates:
                        raise ValueError("NO_CALLS_MATCH_FILTER")
                    self.filter_mode = mode
                    position = next((i for i in candidates if i >= position), candidates[0])
                elif action == "resume":
                    position = next((i for i, r in enumerate(self.rows) if self.store["annotations"].get(r["call_id"], {}).get("status") != "complete"), position)
                elif action == "goto":
                    if type(payload.get("position")) is not int:
                        raise ValueError("POSITION_INVALID")
                    position = payload["position"]
                else:
                    active = self.matching_positions()
                    choices = [i for i in active if i > position] if action == "next" else [i for i in active if i < position]
                    position = (min(choices) if action == "next" else max(choices)) if choices else position
                self.store["position"] = max(0, min(position, len(self.rows) - 1))
            elif action in ("export", "export_complete"):
                final = action == "export_complete"
                export_batch(self.directory / ("reviewed.json" if final else "partial.json"),
                    self.store["annotations"], self.rows, self.calls, self.manifest, final)
                return self.state()
            else:
                raise ValueError("ACTION_INVALID")
            try:
                atomic_json(self.path, self.store)
            except OSError:
                self.store = previous_store
                raise
            return self.state()


def run(args: argparse.Namespace) -> None:
    if args.check:
        session = Session(args)
        print(json.dumps(coverage(session.store["annotations"], session.rows)))
        return
    if not args.reviewer or not re.fullmatch(r"[A-Za-z0-9_-]{1,40}", args.reviewer):
        raise ValueError("REVIEWER_ALIAS_REQUIRED")
    directory = Path("results/private/annotations") / args.partition
    with exclusive_session(directory / "session.lock"):
        session = Session(args)
        from src.annotation_ui import serve
        serve(session, open_browser=not args.no_browser)


def load_sources_partition(source: Path, rows: list[dict]) -> dict[str, list[dict]]:
    """Hash-check selected calls without reading the other partition's content."""
    from src.audit import validate_call
    calls = {}
    for row in rows:
        original = source / row["source"]
        path = original.resolve()
        if original.is_symlink() or not path.is_relative_to(source.resolve()):
            raise ValueError("UNSAFE_SOURCE_PATH")
        raw = path.read_bytes()
        if hashlib.sha256(raw).hexdigest() != row["sha256"]:
            raise ValueError("SOURCE_HASH_MISMATCH")
        call = json.loads(raw.decode("utf-8-sig"))
        if validate_call(call):
            raise ValueError("INVALID_SOURCE_SCHEMA")
        calls[row["call_id"]] = call
    return calls


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--partition", choices=("development", "test"), default="development")
    parser.add_argument("--reviewer", help="Local owner/reviewer alias, not a customer name")
    parser.add_argument("--source", type=Path, default=Path("loan-collection-conversational-data"))
    parser.add_argument("--manifest", type=Path, default=Path("results/private/partition_v1.json"))
    parser.add_argument("--no-browser", action="store_true", help="Print local URL without opening browser")
    parser.add_argument("--check", action="store_true", help="Validate selected partition without displaying calls or editing")
    args = parser.parse_args()
    try:
        run(args)
    except (ValueError, OSError, KeyError, TypeError):
        raise SystemExit("Local annotation session failed validation or file access; no private values logged. Check freeze, sources and lock status.") from None


if __name__ == "__main__":
    main()
