import pytest

from src.hybrid_phase10 import combine, requires_escalation


@pytest.mark.parametrize(
    ("rules", "ml", "expected"),
    [
        ("present", "present", False),
        ("absent", "absent", False),
        ("present", "absent", True),
        ("ambiguous", "absent", True),
        ("unavailable", "present", True),
    ],
)
def test_hybrid_escalates_disagreement_or_uncertainty(rules, ml, expected):
    assert requires_escalation(rules, ml) is expected


def test_hybrid_marks_failed_escalation_for_human_review_not_negative():
    result = combine("present", "absent", "unavailable", "error")
    assert result == {
        "label": "ambiguous",
        "source": "unresolved",
        "escalated": True,
        "human_review_required": True,
    }


def test_hybrid_uses_task_llm_result_only_after_validated_success():
    assert combine("absent", "present", "present", "ok")["label"] == "present"
    assert combine("present", "present", "absent", "ok")["label"] == "present"
