"""Development-only suggestion import and auditable human review; no inference."""
from __future__ import annotations

from copy import deepcopy
from datetime import datetime
import re

from src.partition import digest

CONTENT_FIELDS = ("labels", "evidence", "events", "notes")


def content(record: dict) -> dict:
    return {key: deepcopy(record[key]) for key in CONTENT_FIELDS}


def timestamp_valid(value: object) -> bool:
    try:
        return isinstance(value, str) and datetime.fromisoformat(value).tzinfo is not None
    except ValueError:
        return False


def validate_assistance(record: dict) -> list[str]:
    """Check immutable proposal identity, continuous history and current snapshot."""
    aid = record.get("assistance")
    if not isinstance(aid, dict) or set(aid) != {"proposal", "history", "decision"}:
        return ["ASSISTANCE_SCHEMA_INVALID"]
    proposal = aid["proposal"]
    fields = {"content", "generator", "generated_at", "permission_reference", "deidentification_reference", "id"}
    if not isinstance(proposal, dict) or set(proposal) != fields:
        return ["PROPOSAL_SCHEMA_INVALID"]
    if (not isinstance(proposal["content"], dict) or set(proposal["content"]) != set(CONTENT_FIELDS)
            or not isinstance(proposal["generator"], dict) or set(proposal["generator"]) != {"tool", "provider", "model", "destination"}
            or any(not isinstance(v, str) or not v.strip() or len(v) > 200 for v in proposal["generator"].values())
            or not timestamp_valid(proposal["generated_at"])
            or any(not isinstance(proposal[k], str) or not proposal[k].strip() for k in ("permission_reference", "deidentification_reference"))):
        return ["PROPOSAL_PROVENANCE_INVALID"]
    if proposal["id"] != digest({k: v for k, v in proposal.items() if k != "id"}):
        return ["PROPOSAL_FINGERPRINT_MISMATCH"]
    history = aid["history"]
    if not isinstance(history, list) or not history:
        return ["REVIEW_HISTORY_REQUIRED"]
    previous = None
    for index, entry in enumerate(history):
        if (not isinstance(entry, dict) or set(entry) != {"action", "actor", "at", "before", "after"}
                or entry["action"] not in ("import", "save", "accept", "correct", "reject")
                or not timestamp_valid(entry["at"]) or entry["before"] != previous):
            return ["REVIEW_HISTORY_INVALID"]
        if index == 0:
            if entry["action"] != "import" or entry["actor"] is not None or entry["after"] != proposal["content"]:
                return ["IMPORT_HISTORY_INVALID"]
        elif entry["action"] == "import" or not isinstance(entry["actor"], str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,40}", entry["actor"]):
            return ["REVIEW_ACTOR_REQUIRED"]
        previous = entry["after"]
    if previous != content(record):
        return ["REVIEW_HISTORY_SNAPSHOT_MISMATCH"]
    if history[-1]["at"] != record["updated_at"] or history[-1]["actor"] != record["reviewer"]:
        return ["REVIEW_HISTORY_PROVENANCE_MISMATCH"]
    decision = aid["decision"]
    expected = {"import": "pending", "save": "pending", "accept": "accepted", "correct": "corrected", "reject": "rejected"}
    if decision != expected[history[-1]["action"]]:
        return ["REVIEW_DECISION_INVALID"]
    if decision == "accepted" and content(record) != proposal["content"]:
        return ["ACCEPTED_PROPOSAL_CHANGED"]
    if record["origin"] == "ai_provisional" and (len(history) != 1 or decision != "pending"):
        return ["PROVISIONAL_HISTORY_INVALID"]
    if record["status"] == "complete" and decision not in ("accepted", "corrected"):
        return ["ASSISTED_REVIEW_INCOMPLETE"]
    if record["status"] != "complete" and decision in ("accepted", "corrected"):
        return ["ASSISTED_REVIEW_STATUS_CONFLICT"]
    return []


def add_review_history(before: dict, changed: dict, action: str, actor: str) -> None:
    """Keep generator origin and all previous snapshots even after rejection/correction."""
    if "assistance" not in before:
        return
    aid = deepcopy(before["assistance"])
    if action in ("accept", "complete"):
        action = "accept" if content(changed) == aid["proposal"]["content"] else "correct"
    aid["history"].append({"action": action, "actor": actor, "at": changed["updated_at"],
                           "before": content(before), "after": content(changed)})
    aid["decision"] = {"save": "pending", "accept": "accepted", "correct": "corrected", "reject": "rejected"}[action]
    changed["assistance"] = aid
    changed["origin"] = "human_assisted"


def import_proposals(payload: dict, permission: dict, store: dict, rows: list[dict],
                     calls: dict[str, list[dict]], manifest: dict) -> dict:
    """All-or-nothing import, restricted to approved development IDs. Never overwrite."""
    from src.annotations import blank_record, now, validate_annotation, validate_batch
    if any(r["partition"] != "development" for r in rows) or store["partition"] != "development":
        raise ValueError("DEVELOPMENT_IMPORT_ONLY")
    if (not isinstance(payload, dict) or set(payload) != {"manifest_fingerprint", "proposals"}
            or payload["manifest_fingerprint"] != manifest["fingerprint"]
            or not isinstance(payload["proposals"], list)):
        raise ValueError("IMPORT_ENVELOPE_INVALID")
    expected = {r["call_id"]: r for r in rows}
    if (not isinstance(permission, dict) or permission.get("owner_authorized") is not True or permission.get("deidentification_reviewed") is not True
            or not isinstance(permission.get("approved_by"), str) or not permission["approved_by"].strip()
            or not timestamp_valid(permission.get("approved_at"))
            or not isinstance(permission.get("permitted_call_ids"), list)
            or any(not isinstance(i, str) for i in permission["permitted_call_ids"])
            or not set(permission["permitted_call_ids"]).issubset(expected)
            or any(not isinstance(permission.get(k), str) or not permission[k].strip()
                   for k in ("reference", "provider", "model", "destination", "deidentification_reference"))):
        raise ValueError("DATA_HANDLING_PERMISSION_REQUIRED")
    result = deepcopy(store)
    for proposal in payload["proposals"]:
        fields = {"call_id", "source_sha256", "policy_sha256", *CONTENT_FIELDS,
                  "generator", "generated_at", "permission_reference", "deidentification_reference"}
        if not isinstance(proposal, dict) or set(proposal) != fields:
            raise ValueError("IMPORT_PROPOSAL_FIELDS_INVALID")
        call_id = proposal["call_id"]
        if not isinstance(call_id, str) or call_id not in expected or call_id not in permission["permitted_call_ids"]:
            raise ValueError("IMPORT_CALL_NOT_PERMITTED")
        if call_id in result["annotations"]:
            raise ValueError("IMPORT_WOULD_OVERWRITE_ANNOTATION")
        row = expected[call_id]
        if proposal["source_sha256"] != row["sha256"] or proposal["policy_sha256"] != manifest["policy_sha256"]:
            raise ValueError("IMPORT_SOURCE_OR_POLICY_MISMATCH")
        generator = proposal["generator"]
        if (not isinstance(generator, dict) or generator.get("provider") != permission["provider"]
                or generator.get("model") != permission["model"]
                or generator.get("destination") != permission["destination"]
                or proposal["permission_reference"] != permission["reference"]
                or proposal["deidentification_reference"] != permission["deidentification_reference"]):
            raise ValueError("IMPORT_PERMISSION_MISMATCH")
        record = blank_record(row, manifest)
        record.update(content(proposal))
        record.update(origin="ai_provisional", updated_at=now())
        metadata = {"content": content(proposal), **{k: deepcopy(proposal[k]) for k in (
            "generator", "generated_at", "permission_reference", "deidentification_reference")}}
        metadata["id"] = digest(metadata)
        record["assistance"] = {"proposal": metadata, "decision": "pending", "history": [
            {"action": "import", "actor": None, "at": record["updated_at"], "before": None, "after": content(record)}]}
        errors = validate_annotation(record, row, calls[call_id], manifest)
        if errors:
            raise ValueError(",".join(errors))
        result["annotations"][call_id] = record
    errors = validate_batch(result["annotations"], rows, calls, manifest)
    if errors:
        raise ValueError(",".join(errors))
    return result
