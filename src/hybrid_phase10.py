"""Prediction-only escalation policy for a Phase 10 synthetic hybrid experiment."""
from __future__ import annotations

from typing import Any


def requires_escalation(rule_label: str, ml_label: str) -> bool:
    return (
        rule_label not in ("present", "absent")
        or ml_label not in ("present", "absent")
        or rule_label != ml_label
    )


def combine(
    rule_label: str,
    ml_label: str,
    llm_label: str,
    llm_status: str,
) -> dict[str, Any]:
    if not requires_escalation(rule_label, ml_label):
        return {
            "label": rule_label,
            "source": "rules_ml_agreement",
            "escalated": False,
            "human_review_required": False,
        }
    if llm_status == "ok" and llm_label in ("present", "absent"):
        return {
            "label": llm_label,
            "source": "llm_escalation",
            "escalated": True,
            "human_review_required": False,
        }
    return {
        "label": "ambiguous",
        "source": "unresolved",
        "escalated": True,
        "human_review_required": True,
    }
