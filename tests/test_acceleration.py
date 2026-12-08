"""Regression fixtures are entirely synthetic; no real reviewer claims are created."""
from argparse import Namespace
from copy import deepcopy
import hashlib
import json
from pathlib import Path

import pytest

from scripts.annotate import Session
from src.annotation_assistance import content, import_proposals
from src.annotations import atomic_json, now, validate_annotation
from src.class_support import support_report
from src.partition import make_partition
from src.provider_config import ProviderConfig


@pytest.fixture
def local_session(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    Path("docs").mkdir()
    policy = Path("docs/ANNOTATION_GUIDELINES.md")
    policy.write_text("SYNTHETIC RUBRIC")
    source = Path("source")
    source.mkdir()
    records = []
    for i in range(5):
        call = [dict(speaker=role, text=f"Synthetic turn {i}-{j}", stime=j, etime=j + .5)
                for j, role in enumerate(("Agent", "Customer", "Agent", "Agent"))]
        raw = json.dumps(call).encode()
        name = f"demo{i}.json"
        (source / name).write_bytes(raw)
        records.append(dict(call_id=f"SYNTH_{i}", source=name, sha256=hashlib.sha256(raw).hexdigest()))
    manifest = make_partition(records, [[i] for i in range(5)], hashlib.sha256(policy.read_bytes()).hexdigest(), target=1)
    Path("manifest.json").write_text(json.dumps(manifest))
    args = Namespace(manifest=Path("manifest.json"), source=source, partition="development", reviewer="SYNTHETIC_OWNER")
    return Session(args)


def inputs(session, indexes=(0,)):
    permission = {"owner_authorized": True, "deidentification_reviewed": True,
        "approved_by": "SYNTHETIC_OWNER", "approved_at": now(), "reference": "SYNTHETIC_PERMISSION",
        "provider": "synthetic_provider", "model": "synthetic_model", "destination": "synthetic_only",
        "deidentification_reference": "SYNTHETIC_REVIEW", "permitted_call_ids": [r["call_id"] for r in session.rows]}
    proposals = []
    for i in indexes:
        row = session.rows[i]
        state = session.state()["record"]
        proposals.append({"call_id": row["call_id"], "source_sha256": row["sha256"],
            "policy_sha256": session.manifest["policy_sha256"],
            "labels": {k: "absent" for k in state["labels"]}, "evidence": {k: [] for k in state["evidence"]},
            "events": deepcopy(state["events"]), "notes": "", "generated_at": now(),
            "generator": {"tool": "synthetic_fixture", "provider": "synthetic_provider", "model": "synthetic_model", "destination": "synthetic_only"},
            "permission_reference": permission["reference"], "deidentification_reference": permission["deidentification_reference"]})
    return {"manifest_fingerprint": session.manifest["fingerprint"], "proposals": proposals}, permission


def do_import(session, indexes=(0,)):
    payload, permission = inputs(session, indexes)
    session.store = import_proposals(payload, permission, session.store, session.rows, session.calls, session.manifest)
    return payload, permission


def test_import_is_provisional_not_gold_and_persists(local_session):
    s = local_session
    original_store = deepcopy(s.store)
    payload, permission = inputs(s)
    result = import_proposals(payload, permission, s.store, s.rows, s.calls, s.manifest)
    assert s.store == original_store
    record = next(iter(result["annotations"].values()))
    assert record["origin"] == "ai_provisional" and record["status"] == "draft"
    assert not record["owner_reviewed"] and not record["all_utterances_reviewed"]
    assert record["reviewed_at"] is None and record["reviewer"] is None
    assert record["assistance"]["proposal"]["content"] == content(record)
    atomic_json(s.path, result)
    resumed = Session(s.args)
    assert resumed.store == result
    assert support_report(result["annotations"], s.rows, s.calls, s.manifest)["reviewed_calls"] == 0


@pytest.mark.parametrize("field,value", [("owner_authorized", False), ("deidentification_reviewed", False),
    ("approved_by", ""), ("approved_at", "bad"), ("provider", "wrong"), ("model", "wrong"),
    ("reference", "wrong"), ("deidentification_reference", "wrong"), ("destination", ""), ("permitted_call_ids", [])])
def test_permission_gate(local_session, field, value):
    s = local_session
    payload, permission = inputs(s)
    permission[field] = value
    with pytest.raises(ValueError):
        import_proposals(payload, permission, s.store, s.rows, s.calls, s.manifest)
    assert s.store["annotations"] == {}


def test_no_overwrite_or_partial_import(local_session):
    s = local_session
    payload, permission = do_import(s)
    before = deepcopy(s.store)
    with pytest.raises(ValueError, match="OVERWRITE"):
        import_proposals(payload, permission, s.store, s.rows, s.calls, s.manifest)
    assert s.store == before
    payload, permission = inputs(s, (1, 2))
    payload["proposals"][1]["source_sha256"] = "wrong"
    with pytest.raises(ValueError, match="SOURCE_OR_POLICY"):
        import_proposals(payload, permission, s.store, s.rows, s.calls, s.manifest)
    assert s.store == before


def test_heldout_import_and_assisted_test_annotation_rejected(local_session):
    s = local_session
    payload, permission = inputs(s)
    heldout = next(r for r in s.manifest["records"] if r["partition"] == "test")
    payload["proposals"][0]["call_id"] = heldout["call_id"]
    with pytest.raises(ValueError, match="NOT_PERMITTED"):
        import_proposals(payload, permission, s.store, s.rows, s.calls, s.manifest)
    with pytest.raises(ValueError, match="DEVELOPMENT_IMPORT_ONLY"):
        import_proposals(payload, permission, s.store, [heldout], {}, s.manifest)
    do_import(s)
    record = deepcopy(s.state()["record"])
    assert "TEST_ASSISTANCE_FORBIDDEN" in validate_annotation(record, heldout, s.calls[s.rows[0]["call_id"]], s.manifest)


@pytest.mark.parametrize("mutation", ["owner_reviewed", "wrong_speaker", "bad_id", "false_human_origin"])
def test_provisional_schema_rejects_bad_claims(local_session, mutation):
    s = local_session
    do_import(s)
    record = s.state()["record"]
    if mutation == "owner_reviewed":
        record["owner_reviewed"] = True
    elif mutation == "false_human_origin":
        record["origin"] = "human_manual"
    else:
        record["labels"]["agent_profanity"] = "present"
        record["evidence"]["agent_profanity"] = [1 if mutation == "wrong_speaker" else 99]
    assert validate_annotation(record, s.rows[0], s.calls[s.rows[0]["call_id"]], s.manifest)


def test_rapid_accept_requires_human_and_preserves_ai_origin(local_session):
    s = local_session
    do_import(s)
    original = deepcopy(s.state()["record"]["assistance"]["proposal"])
    data = content(s.state()["record"])
    with pytest.raises(ValueError, match="ATTESTATION"):
        s.action(data | {"action": "accept"})
    record = s.action(data | {"action": "accept", "attest": True})["record"]
    assert record["status"] == "complete" and record["origin"] == "human_assisted"
    assert record["assistance"]["decision"] == "accepted" and record["owner_reviewed"]
    assert record["assistance"]["proposal"] == original
    assert record["assistance"]["history"][-1]["actor"] == "SYNTHETIC_OWNER"
    s.action({"action": "filter_unreviewed"})
    assert s.state()["position"] != 0
    assert 0 not in s.matching_positions()


def test_corrections_and_rejection_keep_original_and_history(local_session):
    s = local_session
    do_import(s)
    original = deepcopy(s.state()["record"]["assistance"]["proposal"])
    data = content(s.state()["record"])
    data["labels"]["agent_profanity"] = "present"
    data["evidence"]["agent_profanity"] = [0]
    s.action(data | {"action": "save"})
    record = s.action(data | {"action": "complete", "attest": True})["record"]
    assert record["assistance"]["decision"] == "corrected"
    assert len(record["assistance"]["history"]) == 3
    rejected = s.action({"action": "reject"})["record"]
    assert rejected["status"] == "draft" and not rejected["owner_reviewed"]
    assert set(rejected["labels"].values()) == {"unlabeled"}
    assert rejected["assistance"]["decision"] == "rejected"
    assert rejected["assistance"]["proposal"] == original
    assert len(rejected["assistance"]["history"]) == 4
    assert s.action({"action": "filter_unreviewed"})["record"]["call_id"] == s.rows[0]["call_id"]


def test_history_tampering_is_detected(local_session):
    s = local_session
    do_import(s)
    record = s.state()["record"]
    record["assistance"]["proposal"]["content"]["notes"] = "changed original"
    assert "PROPOSAL_FINGERPRINT_MISMATCH" in validate_annotation(record, s.rows[0], s.calls[s.rows[0]["call_id"]], s.manifest)


def test_support_separates_provisional_and_reviewed_groups(local_session):
    s = local_session
    do_import(s, (0, 1))
    s.action(content(s.state()["record"]) | {"action": "accept", "attest": True})
    s.action({"action": "goto", "position": 2})
    data = content(s.state()["record"])
    data["labels"] = {"agent_profanity": "present", "customer_profanity": "absent", "privacy_violation": "ambiguous"}
    data["evidence"]["agent_profanity"] = [0]
    data["events"]["ambiguous"] = [3]
    data["notes"] = "Synthetic ambiguity only"
    s.action(data | {"action": "complete", "attest": True})
    report = support_report(s.store["annotations"], s.rows, s.calls, s.manifest)
    assert report["reviewed_calls"] == 2 and report["coverage_by_provenance"]["ai_provisional"] == 1
    ap = report["endpoints"]["agent_profanity"]
    assert ap["reviewed_positive_calls"] == 1 and ap["reviewed_negative_calls"] == 1
    assert ap["reviewed_groups_with_positive"] == 1 and ap["reviewed_groups_with_negative"] == 1
    assert ap["labels_by_provenance"]["ai_provisional"]["absent"] == 1
    event = report["events"]["verification_request"]
    assert event["reviewed_negative_calls"] == 1 and event["excluded_ambiguous_reviewed_calls"] == 1
    assert event["reviewed_negative_utterances"] == 3 and event["unreviewed_calls"] == 2
    assert s.action({"action": "filter_ambiguous"})["position"] == 2
    with pytest.raises(ValueError, match="DEVELOPMENT_SUPPORT_ONLY"):
        support_report({}, s.manifest["records"], {}, s.manifest)


def test_empty_support_is_unknown_not_all_negative(local_session):
    s = local_session
    report = support_report({}, s.rows, s.calls, s.manifest)
    assert not report["reviewed_support_available"]
    assert report["coverage_by_provenance"]["missing"] == 4
    assert report["endpoints"]["privacy_violation"]["reviewed_negative_calls"] == 0
    assert report["events"]["financial_disclosure"]["reviewed_negative_utterances"] == 0


def test_new_import_fields_cannot_claim_review_or_overrule_rubric(local_session):
    s = local_session
    payload, permission = inputs(s)
    payload["proposals"][0]["owner_reviewed"] = True
    with pytest.raises(ValueError, match="FIELDS_INVALID"):
        import_proposals(payload, permission, s.store, s.rows, s.calls, s.manifest)
    payload, permission = inputs(s)
    payload["proposals"][0]["labels"]["privacy_violation"] = "present"
    with pytest.raises(ValueError, match="EVIDENCE_REQUIRED"):
        import_proposals(payload, permission, s.store, s.rows, s.calls, s.manifest)


def test_provider_config_defaults_and_secret_repr():
    assert ProviderConfig.from_env({}).provider == "groq"
    assert not ProviderConfig.from_env({}).external_enabled
    config = ProviderConfig.from_env({"LLM_PROVIDER": "openrouter", "LLM_MODEL": "synthetic-model",
        "LLM_BASE_URL": "https://example.invalid/v1", "LLM_API_KEY": "SYNTHETIC_SECRET"})
    assert config.provider == "openrouter" and config.model == "synthetic-model"
    assert "SYNTHETIC_SECRET" not in repr(config)


@pytest.mark.parametrize("env", [{"LLM_PROVIDER": "local"}, {"LLM_EXTERNAL_ENABLED": "maybe"},
    {"LLM_BASE_URL": "http://example.invalid/v1"}, {"LLM_BASE_URL": "https://user:secret@example.invalid/v1"}])
def test_invalid_provider_config_is_safe(env):
    with pytest.raises(ValueError, match="LLM_"):
        ProviderConfig.from_env(env)
