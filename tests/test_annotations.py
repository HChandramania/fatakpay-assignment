"""All annotations in these tests describe synthetic fixtures only."""
from argparse import Namespace
from copy import deepcopy
import hashlib
import json
from pathlib import Path

import pytest

from scripts.annotate import Session, edit, load_sources_partition, parse_ids
from scripts.check_public_files import public_path
from src.annotations import (atomic_json, blank_record, coverage, exclusive_session,
                             export_batch, read_store, validate_annotation, validate_batch)
from src.partition import (connected_groups, digest, load_sources, make_partition,
                           normalize, review_groups, validate_partition)


@pytest.fixture
def setup_data():
    # Deliberately synthetic ID verification exchange and financial statement.
    call = [
        dict(speaker="Agent", text="Please provide a synthetic customer ID.", stime=0, etime=1),
        dict(speaker="Customer", text="DEMO-ID", stime=1, etime=2),
        dict(speaker="Agent", text="The synthetic check is complete.", stime=2, etime=3),
        dict(speaker="Agent", text="Your demo account is overdue.", stime=3, etime=4),
        dict(speaker="Customer", text="I am frustrated.", stime=4, etime=5),
    ]
    rows = [dict(call_id=f"DEMO_{i}", source=f"demo_{i}.json", sha256=digest(i)) for i in range(5)]
    manifest = make_partition(rows, [[0, 1], [2], [3, 4]], "synthetic-policy", target=1)
    row = next(r for r in manifest["records"] if r["partition"] == "development")
    return call, row, manifest


def valid_complete(setup_data, privacy="absent"):
    call, row, manifest = setup_data
    record = blank_record(row, manifest)
    for command in ("vc 0 1 2", "fd 3", "ap absent", "cp absent", f"pv {privacy}", "complete"):
        record = edit(record, command, "SYNTHETIC_TEST")
    return record


def test_blank_is_not_a_reviewed_negative(setup_data):
    call, row, manifest = setup_data
    record = blank_record(row, manifest)
    assert validate_annotation(record, row, call, manifest) == []
    assert all(label == "unlabeled" for label in record["labels"].values())
    assert "ANNOTATION_NOT_COMPLETE" in validate_annotation(record, row, call, manifest, True)


def test_completed_verification_before_disclosure(setup_data):
    call, row, manifest = setup_data
    record = valid_complete(setup_data)
    assert validate_annotation(record, row, call, manifest, True) == []
    assert record["owner_reviewed"]


@pytest.mark.parametrize("field,value,code", [
    ("call_id", "BAD", "ANNOTATION_IDENTITY_MISMATCH"),
    ("source_sha256", "BAD", "ANNOTATION_IDENTITY_MISMATCH"),
    ("policy_sha256", "BAD", "ANNOTATION_IDENTITY_MISMATCH"),
    ("group_id", "BAD", "ANNOTATION_IDENTITY_MISMATCH"),
    ("partition", "test", "ANNOTATION_IDENTITY_MISMATCH"),
    ("origin", "ai_generated", "ORIGIN_INVALID"),
    ("reviewer", None, "REVIEWER_REQUIRED"),
    ("all_utterances_reviewed", False, "HUMAN_REVIEW_REQUIRED"),
    ("owner_reviewed", False, "HUMAN_REVIEW_REQUIRED"),
    ("updated_at", "invalid", "PROVENANCE_TIME_INVALID"),
    ("notes", None, "NOTES_INVALID"),
])
def test_identity_and_provenance(setup_data, field, value, code):
    call, row, manifest = setup_data
    record = valid_complete(setup_data)
    # A partition mutation must differ even if synthetic selection changes.
    if field == "partition":
        value = "test" if row["partition"] == "development" else "development"
    record[field] = value
    assert code in validate_annotation(record, row, call, manifest)


@pytest.mark.parametrize("ids,code", [([99], "UTTERANCE_IDS_INVALID"), ([-1], "UTTERANCE_IDS_INVALID"),
    ([True], "UTTERANCE_IDS_INVALID"), ([0, 0], "UTTERANCE_IDS_DUPLICATED"),
    ([1], "EVIDENCE_SPEAKER_MISMATCH"), ([], "POSITIVE_EVIDENCE_REQUIRED")])
def test_endpoint_evidence(setup_data, ids, code):
    call, row, manifest = setup_data
    record = valid_complete(setup_data)
    record["labels"]["agent_profanity"] = "present"
    record["evidence"]["agent_profanity"] = ids
    assert code in validate_annotation(record, row, call, manifest)


def test_negative_evidence_conflict(setup_data):
    call, row, manifest = setup_data
    record = valid_complete(setup_data)
    record["evidence"]["customer_profanity"] = [1]
    assert "ENDPOINT_EVIDENCE_CONFLICT" in validate_annotation(record, row, call, manifest)


def test_unanswered_request_and_late_verification(setup_data):
    call, row, manifest = setup_data
    record = blank_record(row, manifest)
    # Reviewer manually identifies an early disclosure. No text rule is run.
    for command in ("vr 0", "fd 0", "ap absent", "cp absent", "pv present 0", "complete"):
        record = edit(record, command, "SYNTHETIC_TEST")
    assert validate_annotation(record, row, call, manifest, True) == []
    record = edit(record, "vc 0 1 2", "SYNTHETIC_TEST")
    assert validate_annotation(record, row, call, manifest) == []
    record["labels"]["privacy_violation"] = "absent"
    record["evidence"]["privacy_violation"] = []
    assert "NEGATIVE_PRIVACY_EVENT_CONFLICT" in validate_annotation(record, row, call, manifest)


def test_same_turn_completion_requires_ambiguity(setup_data):
    call, row, manifest = setup_data
    record = valid_complete(setup_data)
    record["events"]["financial_disclosure"] = [2]
    assert "NEGATIVE_PRIVACY_EVENT_CONFLICT" in validate_annotation(record, row, call, manifest)
    record = edit(record, "notes Synthetic same-turn uncertainty", "SYNTHETIC_TEST")
    record = edit(record, "amb 2", "SYNTHETIC_TEST")
    record = edit(record, "pv ambiguous 2", "SYNTHETIC_TEST")
    record = edit(record, "complete", "SYNTHETIC_TEST")
    assert validate_annotation(record, row, call, manifest, True) == []


def test_ambiguous_requires_note_and_excludes_unlabeled_completion(setup_data):
    call, row, manifest = setup_data
    record = edit(blank_record(row, manifest), "ap ambiguous 0", "SYNTHETIC_TEST")
    assert "AMBIGUITY_NOTE_REQUIRED" in validate_annotation(record, row, call, manifest)
    record = edit(record, "notes Synthetic unclear intent", "SYNTHETIC_TEST")
    assert validate_annotation(record, row, call, manifest) == []
    record = edit(record, "complete", "SYNTHETIC_TEST")
    assert "ENDPOINT_COVERAGE_INCOMPLETE" in validate_annotation(record, row, call, manifest)


def test_invalid_completion_sequence_and_role(setup_data):
    call, row, manifest = setup_data
    record = valid_complete(setup_data)
    record["events"]["verification_completion"] = [dict(request_id=2, response_id=1, completion_id=0)]
    assert "COMPLETION_CHRONOLOGY_INVALID" in validate_annotation(record, row, call, manifest)
    record["events"]["verification_completion"] = [dict(request_id=0, response_id=3, completion_id=4)]
    assert "EVIDENCE_SPEAKER_MISMATCH" in validate_annotation(record, row, call, manifest)


def test_ambiguous_check_cannot_claim_verification(setup_data):
    call, row, manifest = setup_data
    record = valid_complete(setup_data)
    record["events"]["ambiguous"] = [1]
    record["notes"] = "Synthetic uncertainty in response"
    assert "AMBIGUOUS_COMPLETION_SUPPORT" in validate_annotation(record, row, call, manifest)


def test_response_requires_prior_request(setup_data):
    call, row, manifest = setup_data
    record = edit(blank_record(row, manifest), "response 1", "SYNTHETIC_TEST")
    assert "RESPONSE_WITHOUT_PRIOR_REQUEST" in validate_annotation(record, row, call, manifest)


def test_invalid_record_shape_is_safe(setup_data):
    call, row, manifest = setup_data
    assert validate_annotation(None, row, call, manifest) == ["ANNOTATION_FIELDS_INVALID"]


def test_privacy_positive_after_verification_rejected(setup_data):
    call, row, manifest = setup_data
    record = valid_complete(setup_data)
    record = edit(record, "pv present 3", "SYNTHETIC_TEST")
    assert "VIOLATION_CHRONOLOGY_CONFLICT" in validate_annotation(record, row, call, manifest)


def test_customer_originated_disclosure_cannot_be_agent_event(setup_data):
    call, row, manifest = setup_data
    record = valid_complete(setup_data)
    record["events"]["financial_disclosure"] = [1]
    assert "EVIDENCE_SPEAKER_MISMATCH" in validate_annotation(record, row, call, manifest)


def test_edited_complete_returns_to_draft(setup_data):
    record = valid_complete(setup_data)
    revised = edit(record, "notes Synthetic review revision", "SYNTHETIC_TEST")
    assert revised["status"] == "draft" and not revised["owner_reviewed"]
    assert revised["reviewed_at"] is None and not revised["all_utterances_reviewed"]
    assert record["status"] == "complete"


def test_batch_coverage_and_exports(tmp_path, setup_data):
    call, row, manifest = setup_data
    records = {row["call_id"]: valid_complete(setup_data)}
    rows = [r for r in manifest["records"] if r["partition"] == row["partition"]]
    calls = {r["call_id"]: call for r in rows}
    assert "BATCH_COVERAGE_INCOMPLETE" in validate_batch(records, rows, calls, manifest, True)
    with pytest.raises(ValueError):
        export_batch(tmp_path / "complete.json", records, rows, calls, manifest)
    result = export_batch(tmp_path / "partial.json", records, rows, calls, manifest, False)
    assert result["complete"] == 1 and result["remaining"] == len(rows) - 1
    assert not json.loads((tmp_path / "partial.json").read_text())["complete_export"]
    assert coverage({}, rows)["remaining"] == len(rows)
    assert "BATCH_UNEXPECTED_CALL_IDS" in validate_batch({"UNKNOWN": {}}, rows, calls, manifest)


def test_atomic_store_resume_and_corruption(tmp_path, setup_data):
    _, _, manifest = setup_data
    path = tmp_path / "session.json"
    store = read_store(path, manifest, "development")
    store["position"] = 2
    atomic_json(path, store)
    assert read_store(path, manifest, "development")["position"] == 2
    assert not list(tmp_path.glob("*.tmp"))
    with pytest.raises(ValueError):
        read_store(path, manifest, "test")
    path.write_text("{")
    with pytest.raises(ValueError, match="STORE_INVALID"):
        read_store(path, manifest, "development")


def test_atomic_write_failure_retains_last_save(tmp_path):
    path = tmp_path / "session.json"
    atomic_json(path, {"safe": 1})
    with pytest.raises(ValueError):
        atomic_json(path, {"bad": float("nan")})
    assert json.loads(path.read_text()) == {"safe": 1}
    assert not list(tmp_path.glob("*.tmp"))


def test_exclusive_writer_lock(tmp_path):
    path = tmp_path / "session.lock"
    with exclusive_session(path):
        with pytest.raises(ValueError, match="SESSION_ALREADY_OPEN"):
            with exclusive_session(path):
                pass
    assert not path.exists()


def test_deterministic_whole_group_partition(setup_data):
    _, _, manifest = setup_data
    rows = [dict(call_id=f"SYNTH_{i}", source=f"{i}.json", sha256=digest(i)) for i in range(10)]
    groups = [[0, 1], [2, 3, 4], [5, 6], [7, 8, 9]]
    first = make_partition(rows, groups, "policy", target=2)
    assert first == make_partition(rows, groups, "policy", target=2)
    assert sum(r["partition"] == "test" for r in first["records"]) == 2
    validate_partition(first)
    assert manifest["seed"] == 20261207


def test_partition_overlap_and_fingerprint_tampering(setup_data):
    _, _, manifest = setup_data
    bad = deepcopy(manifest)
    bad["seed"] += 1
    with pytest.raises(ValueError, match="FINGERPRINT"):
        validate_partition(bad)
    bad = deepcopy(manifest)
    bad["records"].append(bad["records"][0])
    bad["fingerprint"] = digest({k: v for k, v in bad.items() if k != "fingerprint"})
    with pytest.raises(ValueError, match="CALL_OVERLAP"):
        validate_partition(bad)
    bad = deepcopy(manifest)
    pair = next(g for g in ({r["group_id"] for r in bad["records"]}) if sum(r["group_id"] == g for r in bad["records"]) > 1)
    row = next(r for r in bad["records"] if r["group_id"] == pair)
    row["partition"] = "test" if row["partition"] == "development" else "development"
    bad["fingerprint"] = digest({k: v for k, v in bad.items() if k != "fingerprint"})
    with pytest.raises(ValueError, match="GROUP_OVERLAP"):
        validate_partition(bad)


def test_group_coverage_and_single_group_rejected():
    rows = [dict(call_id="SYNTH_A", sha256="a"), dict(call_id="SYNTH_B", sha256="b")]
    with pytest.raises(ValueError, match="GROUP_COVERAGE"):
        make_partition(rows, [[0]], "policy")
    with pytest.raises(ValueError, match="INSUFFICIENT_INDEPENDENT"):
        make_partition(rows, [[0, 1]], "policy")
    assert connected_groups(4, [(0, 1), (1, 2)]) == [[0, 1, 2], [3]]


def test_similarity_normalization_and_generic_greeting():
    def utterance(text):
        return dict(speaker="Agent", text=text, stime=0, etime=1)
    a = [utterance("Hello"), utterance("Entirely different synthetic background is discussed.")]
    b = [utterance("Hello"), utterance("The fictional shipment arrived with a damaged box.")]
    groups, summary, _ = review_groups([a, deepcopy(a), b])
    assert sorted(map(len, groups)) == [1, 2]
    assert summary["edge_count"] == 1
    assert normalize([utterance("  ＤＥＭＯ  TEXT ")]) == "demo text"


def test_hash_integrity_and_partition_content_isolation(tmp_path):
    data = [dict(speaker="Agent", text="SYNTHETIC ONLY", stime=0, etime=1)]
    path = tmp_path / "demo.json"
    raw = json.dumps(data).encode()
    path.write_bytes(raw)
    rows = [dict(call_id="DEMO", source="demo.json", sha256=hashlib.sha256(raw).hexdigest())]
    assert load_sources(tmp_path, rows) == {"DEMO": data}
    # A corrupt other-partition file must not be read by the selected-partition loader.
    (tmp_path / "heldout.json").write_text("not json")
    assert load_sources_partition(tmp_path, rows) == {"DEMO": data}
    path.write_text("[]")
    with pytest.raises(ValueError, match="SOURCE_HASH"):
        load_sources_partition(tmp_path, rows)


@pytest.mark.parametrize("path", ["loan-collection-conversational-data/call.json", "results/private/partition.json",
    "data/annotations.jsonl", ".env", "docs/private_notes.md", "src/private/dump.py", "tests/fixtures/private.json"])
def test_private_path_guard(path):
    assert not public_path(path)


def test_public_path_guard_and_terminal_control_safety():
    assert public_path("src/annotations.py") and public_path("docs/ANNOTATION_GUIDELINES.md")
    assert "text.textContent=row.text" in Path("src/annotation_ui.html").read_text(encoding="utf-8")
    assert parse_ids("1,3") == [1, 3]
    assert parse_ids("-") == []
    with pytest.raises(ValueError):
        parse_ids("true")


def test_local_ui_autosave_resume_export_and_navigation(tmp_path, monkeypatch):
    # Full interactive exercise with synthetic content; never opens the real corpus.
    monkeypatch.chdir(tmp_path)
    Path("docs").mkdir()
    Path("docs/ANNOTATION_GUIDELINES.md").write_text("SYNTHETIC POLICY")
    source = Path("source")
    source.mkdir()
    rows = []
    for i in range(3):
        raw = json.dumps([dict(speaker="Agent", text=f"Synthetic greeting {i}.", stime=0, etime=1)]).encode()
        path = source / f"demo{i}.json"
        path.write_bytes(raw)
        rows.append(dict(call_id=f"DEMO_{i}", source=path.name, sha256=hashlib.sha256(raw).hexdigest()))
    manifest = make_partition(rows, [[0], [1], [2]], hashlib.sha256(Path("docs/ANNOTATION_GUIDELINES.md").read_bytes()).hexdigest(), target=1)
    Path("manifest.json").write_text(json.dumps(manifest))
    args = Namespace(source=source, manifest=Path("manifest.json"), partition="development", reviewer="SYNTHETIC_TEST", check=False)
    session = Session(args)
    record = session.state()["record"]
    payload = {key: record[key] for key in ("labels", "evidence", "events", "notes")}
    payload["labels"] = {key: "absent" for key in record["labels"]}
    with pytest.raises(ValueError, match="ATTESTATION"):
        session.action(payload | {"action": "complete"})
    session.action(payload | {"action": "save"})
    session.action(payload | {"action": "complete", "attest": True})
    session.action({"action": "export"})
    session.action({"action": "next"})
    saved = json.loads(Path("results/private/annotations/development/session.json").read_text())
    assert saved["position"] == 1
    assert coverage(saved["annotations"], [r for r in manifest["records"] if r["partition"] == "development"])["complete"] == 1
    assert Path("results/private/annotations/development/partial.json").exists()
    resumed = Session(args)
    assert resumed.state()["position"] == 1
    resumed.action({"action": "prev"})
    assert json.loads(Path("results/private/annotations/development/session.json").read_text())["position"] == 0


def test_prepare_is_idempotent_and_rejects_policy_drift(tmp_path, monkeypatch):
    import scripts.prepare_annotations as prepare
    source = tmp_path / "source"
    source.mkdir()
    private = tmp_path / "private"
    private.mkdir()
    policy = tmp_path / "policy.md"
    policy.write_text("SYNTHETIC POLICY")
    records = []
    for i, text in enumerate(("Synthetic fruit orchard.", "Fictional ocean expedition.", "Imaginary mechanical device.")):
        raw = json.dumps([dict(speaker="Agent", text=text, stime=0, etime=1)]).encode()
        filename = f"demo{i}.json"
        (source / filename).write_bytes(raw)
        records.append(dict(call_id=f"SYNTHETIC_{i}", source=filename, sha256=hashlib.sha256(raw).hexdigest()))
    (private / "inventory.json").write_text(json.dumps(records))
    monkeypatch.setattr(prepare, "PRIVATE", private)
    monkeypatch.setattr(prepare, "MANIFEST", private / "partition_v1.json")
    monkeypatch.setattr(prepare, "POLICY", policy)
    monkeypatch.setattr(prepare, "SOURCE", source)
    prepare.main()
    frozen = (private / "partition_v1.json").read_bytes()
    prepare.main()
    assert (private / "partition_v1.json").read_bytes() == frozen

    policy.write_text("CHANGED SYNTHETIC POLICY")
    with pytest.raises(ValueError, match="FROZEN_POLICY_CHANGED"):
        prepare.main()
    assert (private / "partition_v1.json").read_bytes() == frozen


def test_loopback_http_ui_privacy_and_csrf(capsys):
    import http.client
    import threading
    from urllib.parse import urlsplit
    from src.annotation_ui import make_server
    class SyntheticSession:
        def state(self):
            return {"synthetic": True}
        def action(self, payload):
            if payload.get("action") == "invalid":
                raise ValueError("SECRET_SENTINEL must never be echoed")
            return {"saved": True}
    server, url = make_server(SyntheticSession())
    assert server.server_address[0] == "127.0.0.1"
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    parsed = urlsplit(url)
    conn = http.client.HTTPConnection(parsed.hostname, parsed.port, timeout=3)
    try:
        conn.request("GET", parsed.path)
        response = conn.getresponse()
        assert response.status == 200 and response.getheader("Cache-Control") == "no-store"
        html = response.read().decode()
        assert "Private conversation annotation" in html
        conn.request("GET", "/wrong-token/api")
        assert conn.getresponse().status == 404
        conn.close()
        conn = http.client.HTTPConnection(parsed.hostname, parsed.port, timeout=3)
        conn.request("POST", parsed.path + "api", '{}', {"Content-Type": "application/json", "Origin": "https://example.invalid"})
        response = conn.getresponse()
        assert response.status == 403
        response.read()
        conn.request("POST", parsed.path + "api", '{"action":"save"}', {"Content-Type": "application/json", "Origin": f"http://127.0.0.1:{parsed.port}"})
        response = conn.getresponse()
        assert response.status == 200 and json.loads(response.read()) == {"saved": True}
        conn.request("POST", parsed.path + "api", '{"action":"invalid"}', {"Content-Type": "application/json", "Origin": f"http://127.0.0.1:{parsed.port}"})
        response = conn.getresponse()
        assert response.status == 400
        assert "SECRET_SENTINEL" not in response.read().decode()
        assert capsys.readouterr().out == ""
    finally:
        conn.close()
        server.shutdown()
        server.server_close()
        thread.join(timeout=3)
