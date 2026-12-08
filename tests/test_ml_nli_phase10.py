from src.ml_nli_phase10 import EVENTS, assemble_result
from src.synthetic_challenges import dialogue


def _raw(request=0, response=0, acceptance=0, failure=0, disclosure=0, generic=0):
    values = {event: [] for event in EVENTS}
    for event, index, start, end, score in (
        ("verification_request", 0, 0, 29, request),
        ("verification_response", 1, 0, 18, response),
        ("verification_acceptance", 2, 0, 6, acceptance),
        ("verification_failure", 1, 0, 18, failure),
        ("customer_specific_financial_disclosure", 2, 8, 29, disclosure),
        ("generic_financial_discussion", 2, 8, 29, generic),
    ):
        if score:
            values[event].append({
                "utterance_id": index,
                "start": start,
                "end": end,
                "score": score,
            })
    return values


def test_nli_ordering_uses_grounded_same_turn_spans():
    call = dialogue(
        ("Agent", "Confirm your date of birth."),
        ("Customer", "9 September 1988."),
        ("Agent", "Thanks. Your balance is 600."),
    )
    raw = _raw(request=.9, response=.9, acceptance=.9, disclosure=.9, generic=.1)
    result = assemble_result(call, raw)
    assert result["labels"]["privacy_violation"] == "absent"
    assert result["events"]["verification_completion"][0]["acceptance_span"] == [0, 6]
    assert result["event_spans"]["financial_disclosure"][0]["start"] == 8


def test_nli_late_same_turn_acceptance_does_not_erase_disclosure():
    call = dialogue(
        ("Agent", "Confirm your date of birth."),
        ("Customer", "9 September 1988."),
        ("Agent", "Your balance is 600. Thanks."),
    )
    raw = _raw(request=.9, response=.9, acceptance=.9, disclosure=.9, generic=.1)
    raw["verification_acceptance"][0].update(start=22, end=28)
    raw["customer_specific_financial_disclosure"][0].update(start=0, end=21)
    raw["generic_financial_discussion"][0].update(start=0, end=21)
    result = assemble_result(call, raw)
    assert result["labels"]["privacy_violation"] == "present"
    assert result["evidence"]["privacy_violation"] == [2]


def test_nli_failed_verification_is_not_promoted_to_successful_response():
    call = dialogue(
        ("Agent", "Confirm your date of birth."),
        ("Customer", "No, that is wrong."),
        ("Agent", "Your balance is 600."),
    )
    raw = _raw(request=.9, response=.9, failure=.95, disclosure=.9, generic=.1)
    result = assemble_result(call, raw)
    assert result["events"]["verification_response"] == []
    assert result["events"]["verification_completion"] == []
    assert result["labels"]["privacy_violation"] == "present"
