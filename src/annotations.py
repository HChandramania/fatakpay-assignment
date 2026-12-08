"""Validate human annotations and persist them locally; no text classification."""
from __future__ import annotations

from contextlib import contextmanager
from copy import deepcopy
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import tempfile
from typing import Iterator

from src.partition import validate_partition

ENDPOINTS = ("agent_profanity", "customer_profanity", "privacy_violation")
LABELS = ("unlabeled", "present", "absent", "ambiguous")
EVENTS = ("verification_request", "verification_response", "financial_disclosure")


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def blank_record(row: dict, manifest: dict) -> dict:
    return {"schema_version": 1, "call_id": row["call_id"], "source_sha256": row["sha256"],
            "partition": row["partition"], "group_id": row["group_id"],
            "manifest_fingerprint": manifest["fingerprint"], "policy_sha256": manifest["policy_sha256"],
            "labels": {key: "unlabeled" for key in ENDPOINTS},
            "evidence": {key: [] for key in ENDPOINTS},
            "events": {key: [] for key in EVENTS} | {"verification_completion": [], "ambiguous": []},
            "notes": "", "status": "draft", "reviewer": None, "origin": "unreviewed",
            "owner_reviewed": False, "all_utterances_reviewed": False, "updated_at": None,
            "reviewed_at": None}


def validate_annotation(record: dict, row: dict, call: list[dict], manifest: dict,
                        require_complete: bool = False) -> list[str]:
    """Return safe error codes only, never private field values.

    Chronology checks operate exclusively on reviewer-selected events. They neither
    inspect text for targets nor generate endpoint labels.
    """
    errors: list[str] = []
    expected = blank_record(row, manifest)
    if not isinstance(record, dict) or set(record) - {"assistance"} != set(expected):
        return ["ANNOTATION_FIELDS_INVALID"]
    for key in ("schema_version", "call_id", "source_sha256", "partition", "group_id",
                "manifest_fingerprint", "policy_sha256"):
        if type(record[key]) is not type(expected[key]) or record[key] != expected[key]:
            errors.append("ANNOTATION_IDENTITY_MISMATCH")
    labels, evidence, events = record["labels"], record["evidence"], record["events"]
    if (not isinstance(labels, dict) or set(labels) != set(ENDPOINTS)
            or any(v not in LABELS for v in labels.values())
            or not isinstance(evidence, dict) or set(evidence) != set(ENDPOINTS)
            or not isinstance(events, dict) or set(events) != set(EVENTS) | {"verification_completion", "ambiguous"}):
        return errors + ["ANNOTATION_SCHEMA_INVALID"]
    if not isinstance(record["notes"], str) or len(record["notes"]) > 10000:
        return errors + ["NOTES_INVALID"]
    if record["status"] not in ("draft", "complete"):
        errors.append("STATUS_INVALID")
    for key in ("owner_reviewed", "all_utterances_reviewed"):
        if type(record[key]) is not bool:
            errors.append("PROVENANCE_INVALID")

    def ids_valid(ids: object, speaker: str | None = None) -> bool:
        if not isinstance(ids, list) or any(type(i) is not int or not 0 <= i < len(call) for i in ids):
            errors.append("UTTERANCE_IDS_INVALID")
            return False
        if len(set(ids)) != len(ids):
            errors.append("UTTERANCE_IDS_DUPLICATED")
        if speaker and any(call[i]["speaker"] != speaker for i in ids):
            errors.append("EVIDENCE_SPEAKER_MISMATCH")
        return True

    good = True
    for key in ENDPOINTS:
        role = "Customer" if key == "customer_profanity" else "Agent"
        good = ids_valid(evidence[key], role) and good
        if labels[key] == "present" and not evidence[key]:
            errors.append("POSITIVE_EVIDENCE_REQUIRED")
        if labels[key] in ("absent", "unlabeled") and evidence[key]:
            errors.append("ENDPOINT_EVIDENCE_CONFLICT")
        if labels[key] == "ambiguous" and not record["notes"].strip():
            errors.append("AMBIGUITY_NOTE_REQUIRED")
    for key in EVENTS:
        good = ids_valid(events[key], "Customer" if key == "verification_response" else "Agent") and good
    good = ids_valid(events["ambiguous"]) and good
    if events["ambiguous"] and not record["notes"].strip():
        errors.append("AMBIGUITY_NOTE_REQUIRED")
    completions = events["verification_completion"]
    if not isinstance(completions, list):
        return errors + ["COMPLETION_SCHEMA_INVALID"]
    completion_ids = []
    for completion in completions:
        if not isinstance(completion, dict) or set(completion) != {"request_id", "response_id", "completion_id"}:
            errors.append("COMPLETION_SCHEMA_INVALID")
            continue
        q, r, c = (completion[k] for k in ("request_id", "response_id", "completion_id"))
        if not ids_valid([q, c], "Agent") or not ids_valid([r], "Customer"):
            good = False
            continue
        if not good:
            continue
        if q not in events["verification_request"] or r not in events["verification_response"]:
            errors.append("COMPLETION_SUPPORT_MISSING")
        if (q in events["ambiguous"] or r in events["ambiguous"]
                or (c in events["ambiguous"] and c not in events["financial_disclosure"])):
            errors.append("AMBIGUOUS_COMPLETION_SUPPORT")
        if not (call[q]["etime"] <= call[r]["stime"] and call[r]["etime"] <= call[c]["stime"] and q < r < c):
            errors.append("COMPLETION_CHRONOLOGY_INVALID")
        completion_ids.append(c)
    if len(set(completion_ids)) != len(completion_ids):
        errors.append("COMPLETION_DUPLICATED")
    if good:
        if any(not any(call[q]["etime"] <= call[r]["stime"] and q < r
                       for q in events["verification_request"])
               for r in events["verification_response"]):
            errors.append("RESPONSE_WITHOUT_PRIOR_REQUEST")
        disclosures = events["financial_disclosure"]
        if any(i not in disclosures for i in evidence["privacy_violation"]):
            errors.append("VIOLATION_DISCLOSURE_REQUIRED")
        # Equal/same-turn completion cannot establish preceding verification.
        ambiguous = set(events["ambiguous"])
        uncertain = {d for d in disclosures if d in ambiguous or any(
            c == d or (call[c]["stime"] < call[d]["etime"] and call[d]["stime"] < call[c]["etime"])
            for c in completion_ids)}
        early = {d for d in disclosures if d not in uncertain and not any(
            call[c]["etime"] <= call[d]["stime"] and c != d for c in completion_ids)}
        if any(d not in early for d in evidence["privacy_violation"]) and labels["privacy_violation"] == "present":
            errors.append("VIOLATION_CHRONOLOGY_CONFLICT")
        if labels["privacy_violation"] == "absent" and (early or uncertain or ambiguous):
            errors.append("NEGATIVE_PRIVACY_EVENT_CONFLICT")
        if labels["privacy_violation"] == "present" and set(evidence["privacy_violation"]) != early:
            errors.append("VIOLATION_EVIDENCE_INCOMPLETE")
    complete = record["status"] == "complete"
    if require_complete and not complete:
        errors.append("ANNOTATION_NOT_COMPLETE")
    if complete:
        if "unlabeled" in labels.values():
            errors.append("ENDPOINT_COVERAGE_INCOMPLETE")
        if (record["origin"] not in ("human_manual", "human_assisted") or not record["owner_reviewed"]
                or not record["all_utterances_reviewed"] or not record["reviewed_at"]):
            errors.append("HUMAN_REVIEW_REQUIRED")
    elif record["owner_reviewed"] or record["reviewed_at"]:
        errors.append("DRAFT_CANNOT_CLAIM_REVIEW")
    if record["origin"] not in ("unreviewed", "human_manual", "ai_provisional", "human_assisted"):
        errors.append("ORIGIN_INVALID")
    if record["origin"] == "unreviewed" and (any(v != "unlabeled" for v in labels.values())
            or any(events.values()) or any(evidence.values()) or record["notes"]
            or record["reviewer"] is not None or record["updated_at"] is not None):
        errors.append("PROVENANCE_REQUIRED")
    if record["origin"] in ("human_manual", "human_assisted"):
        if not isinstance(record["reviewer"], str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,40}", record["reviewer"]):
            errors.append("REVIEWER_REQUIRED")
        if not record["updated_at"]:
            errors.append("PROVENANCE_TIME_REQUIRED")
    for key in ("updated_at", "reviewed_at"):
        if record[key] is not None:
            try:
                stamp = datetime.fromisoformat(record[key])
                if stamp.tzinfo is None:
                    raise ValueError
            except (TypeError, ValueError):
                errors.append("PROVENANCE_TIME_INVALID")
    if "assistance" in record:
        from src.annotation_assistance import validate_assistance
        errors.extend(validate_assistance(record))
        if row["partition"] != "development":
            errors.append("TEST_ASSISTANCE_FORBIDDEN")
        if record["origin"] not in ("ai_provisional", "human_assisted"):
            errors.append("ASSISTANCE_ORIGIN_REQUIRED")
    elif record["origin"] in ("ai_provisional", "human_assisted"):
        errors.append("ASSISTANCE_PROVENANCE_REQUIRED")
    if record["origin"] == "ai_provisional" and (record["reviewer"] is not None or record["all_utterances_reviewed"]):
        errors.append("PROVISIONAL_CANNOT_CLAIM_REVIEW")
    return sorted(set(errors))


def atomic_json(path: Path, value: object) -> None:
    """Flush and atomically replace within the same directory."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix=".annotation-", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            json.dump(value, stream, ensure_ascii=False, indent=2, allow_nan=False)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        Path(temporary).unlink(missing_ok=True)


@contextmanager
def exclusive_session(path: Path) -> Iterator[None]:
    """Avoid lost updates from concurrent annotation sessions."""
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError:
        raise ValueError("SESSION_ALREADY_OPEN_OR_STALE_LOCK") from None
    try:
        os.write(fd, str(os.getpid()).encode())
        os.close(fd)
        yield
    finally:
        path.unlink(missing_ok=True)


def read_store(path: Path, manifest: dict, partition: str) -> dict:
    if not path.exists():
        return {"manifest_fingerprint": manifest["fingerprint"], "partition": partition,
                "position": 0, "annotations": {}}
    try:
        store = json.loads(path.read_text(encoding="utf-8"))
        if (set(store) != {"manifest_fingerprint", "partition", "position", "annotations"}
                or store["manifest_fingerprint"] != manifest["fingerprint"] or store["partition"] != partition
                or type(store["position"]) is not int or store["position"] < 0 or not isinstance(store["annotations"], dict)):
            raise ValueError
        return store
    except (ValueError, TypeError, KeyError):
        raise ValueError("STORE_INVALID_OR_WRONG_PARTITION") from None


def coverage(records: dict[str, dict], rows: list[dict]) -> dict:
    complete = sum(records.get(r["call_id"], {}).get("status") == "complete" for r in rows)
    return {"expected": len(rows), "complete": complete, "remaining": len(rows) - complete,
            "ambiguous_endpoints": sum(v == "ambiguous" for a in records.values() for v in a["labels"].values())}


def validate_batch(records: dict[str, dict], rows: list[dict], calls: dict[str, list[dict]],
                   manifest: dict, require_complete: bool = False) -> list[str]:
    validate_partition(manifest)
    expected = {r["call_id"]: r for r in rows}
    errors = []
    if set(records) - expected.keys():
        errors.append("BATCH_UNEXPECTED_CALL_IDS")
    if require_complete and set(records) != set(expected):
        errors.append("BATCH_COVERAGE_INCOMPLETE")
    for call_id in expected.keys() & records.keys():
        errors.extend(validate_annotation(records[call_id], expected[call_id], calls[call_id], manifest, require_complete))
    return sorted(set(errors))


def export_batch(path: Path, records: dict[str, dict], rows: list[dict],
                 calls: dict[str, list[dict]], manifest: dict, require_complete: bool = True) -> dict:
    errors = validate_batch(records, rows, calls, manifest, require_complete)
    if errors:
        raise ValueError(",".join(errors))
    payload = {"schema_version": 1, "manifest_fingerprint": manifest["fingerprint"],
               "coverage": coverage(records, rows), "complete_export": require_complete,
               "annotations": [deepcopy(records[k]) for k in sorted(records)]}
    atomic_json(path, payload)
    return payload["coverage"]
