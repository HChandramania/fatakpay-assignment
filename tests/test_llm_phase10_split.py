import pytest

from src.llm_phase10_split import (
    ExtractionFailure,
    PRIVACY_SCHEMA,
    PROFANITY_SCHEMA,
    classify_privacy,
    classify_profanity,
)
from src.synthetic_challenges import dialogue


def _privacy(acceptance_quote, disclosure_quote, turn):
    return {
        "verification_requests": [{"utterance_id": 0, "quote": "Confirm your date of birth."}],
        "verification_responses": [{"utterance_id": 1, "quote": "9 September 1988."}],
        "verification_acceptances": [{
            "utterance_id": 2,
            "quote": acceptance_quote,
            "acceptance_kind": "contextual",
        }],
        "verification_failures": [],
        "financial_disclosures": [{"utterance_id": 2, "quote": disclosure_quote}],
    }


def test_split_schemas_are_minimal_and_strict():
    for schema in (PROFANITY_SCHEMA, PRIVACY_SCHEMA):
        assert schema["type"] == "object"
        assert schema["additionalProperties"] is False
        assert set(schema["required"]) == set(schema["properties"])


def test_split_privacy_aggregation_respects_same_turn_order():
    accepted_first = dialogue(
        ("Agent", "Confirm your date of birth."),
        ("Customer", "9 September 1988."),
        ("Agent", "Thanks. Your balance is 600."),
    )
    result = classify_privacy(_privacy("Thanks", "Your balance is 600", accepted_first), accepted_first)
    assert result["labels"]["privacy_violation"] == "absent"

    disclosure_first = dialogue(
        ("Agent", "Confirm your date of birth."),
        ("Customer", "9 September 1988."),
        ("Agent", "Your balance is 600. Thanks."),
    )
    result = classify_privacy(_privacy("Thanks", "Your balance is 600", disclosure_first), disclosure_first)
    assert result["labels"]["privacy_violation"] == "present"


def test_split_privacy_failure_suppresses_verification_success():
    call = dialogue(
        ("Agent", "Confirm your date of birth."),
        ("Customer", "No, that is wrong."),
        ("Agent", "Your balance is 600."),
    )
    value = {
        "verification_requests": [{"utterance_id": 0, "quote": "Confirm your date of birth."}],
        "verification_responses": [],
        "verification_acceptances": [],
        "verification_failures": [{"utterance_id": 1, "quote": "No, that is wrong."}],
        "financial_disclosures": [{"utterance_id": 2, "quote": "Your balance is 600."}],
    }
    result = classify_privacy(value, call)
    assert result["events"]["verification_completion"] == []
    assert result["labels"]["privacy_violation"] == "present"


def test_split_privacy_keeps_multiple_disclosure_spans():
    call = dialogue(
        ("Agent", "Your payment of 600 failed, and your balance is 4,200."),
    )
    value = {
        "verification_requests": [],
        "verification_responses": [],
        "verification_acceptances": [],
        "verification_failures": [],
        "financial_disclosures": [
            {"utterance_id": 0, "quote": "payment of 600 failed"},
            {"utterance_id": 0, "quote": "balance is 4,200"},
        ],
    }
    result = classify_privacy(value, call)
    assert result["events"]["financial_disclosure"] == [0]
    assert len(result["event_spans"]["financial_disclosure"]) == 2
    assert result["labels"]["privacy_violation"] == "present"


def test_split_outputs_reject_wrong_speaker_and_unanchored_quotes():
    call = dialogue(("Agent", "You are a moron."))
    with pytest.raises(ExtractionFailure, match="EVENT_QUOTE_OR_ROLE_INVALID"):
        classify_profanity({
            "agent_abuse": [],
            "customer_abuse": [{"utterance_id": 0, "quote": "You are a moron."}],
            "uncertain_abuse": [],
        }, call)

    invalid = {
        "verification_requests": [{"utterance_id": 0, "quote": "invented request"}],
        "verification_responses": [],
        "verification_acceptances": [],
        "verification_failures": [],
        "financial_disclosures": [],
    }
    with pytest.raises(ExtractionFailure, match="EVENT_QUOTE_OR_ROLE_INVALID"):
        classify_privacy(invalid, call)
