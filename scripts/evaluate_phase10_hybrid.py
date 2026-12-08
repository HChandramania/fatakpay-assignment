"""Replay a prediction-only hybrid policy on frozen Phase 10 synthetic artifacts."""
from __future__ import annotations

from collections import Counter
import json
from pathlib import Path
from typing import Any

from src.annotations import atomic_json
from src.evaluation import metrics
from src.hybrid_phase10 import combine
from src.phase10_benchmark import ENDPOINTS

ROOT = Path("results/private")
PUBLIC = Path("results/public/phase10_hybrid_evaluation.json")
PRIVATE = ROOT / "phase10_hybrid_evaluation.json"
FROZEN = ROOT / "phase10_synthetic_benchmark.json"
DETECTORS = ROOT / "phase10_detector_predictions_v2.json"
LLM_DEV = ROOT / "phase10_llm_split_development_v1.json"
LLM_EVAL = ROOT / "phase10_llm_synthetic_evaluation.json"
BASELINES = {
    "agent_profanity": ("phase8_regex", "detoxify_phase10_selected"),
    "customer_profanity": ("phase8_regex", "detoxify_phase10_selected"),
    "privacy_violation": ("phase8_regex", "ml_nli_privacy"),
}
TASK_FOR_ENDPOINT = {
    "agent_profanity": "profanity",
    "customer_profanity": "profanity",
    "privacy_violation": "privacy",
}


def _read_llm(path: Path) -> dict[str, dict]:
    artifact = json.loads(path.read_text(encoding="utf-8"))
    return {row["case_id"]: row for row in artifact["records"]}


def _eligible_cases(cases: list[dict], partition: str, endpoint: str) -> list[dict]:
    return [
        case for case in cases
        if case["partition"] == partition
        and case["labels"][endpoint] in ("present", "absent")
    ]


def _evaluate(
    cases: list[dict],
    detector_rows: dict[str, dict],
    llm_rows: dict[str, dict],
    partition: str,
) -> tuple[dict, list[dict], dict]:
    hybrid_rows = []
    task_escalations: set[tuple[str, str]] = set()
    endpoint_escalations = Counter()
    for case in cases:
        if case["partition"] != partition:
            continue
        case_id = case["case_id"]
        row: dict[str, Any] = {
            "case_id": case_id,
            "truth": case["labels"],
            "endpoints": {},
        }
        for endpoint in ENDPOINTS:
            rule_name, ml_name = BASELINES[endpoint]
            rule_label = detector_rows[case_id]["methods"][rule_name][endpoint]
            ml_label = detector_rows[case_id]["methods"][ml_name][endpoint]
            task = TASK_FOR_ENDPOINT[endpoint]
            llm_task = llm_rows[case_id]["tasks"][task]
            llm_label = llm_rows[case_id]["labels"][endpoint]
            decision = combine(
                rule_label,
                ml_label,
                llm_label,
                llm_task["status"],
            )
            row["endpoints"][endpoint] = {
                **decision,
                "rule_label": rule_label,
                "ml_label": ml_label,
                "llm_status": llm_task["status"],
            }
            if decision["escalated"]:
                endpoint_escalations[endpoint] += 1
                task_escalations.add((case_id, task))
        hybrid_rows.append(row)

    report = {}
    for endpoint in ENDPOINTS:
        selected = _eligible_cases(cases, partition, endpoint)
        case_rows = {row["case_id"]: row for row in hybrid_rows}
        truth = [case["labels"][endpoint] for case in selected]
        decisions = [
            case_rows[case["case_id"]]["endpoints"][endpoint]
            for case in selected
        ]
        report[endpoint] = metrics(
            truth,
            [item["label"] for item in decisions],
            [
                "abstention" if item["human_review_required"] else "success"
                for item in decisions
            ],
        )
    workload = {
        "endpoint_escalations": dict(endpoint_escalations),
        "unique_task_requests": len(task_escalations),
        "profanity_requests": sum(task == "profanity" for _, task in task_escalations),
        "privacy_requests": sum(task == "privacy" for _, task in task_escalations),
        "eligible_endpoint_decisions": sum(
            len(_eligible_cases(cases, partition, endpoint))
            for endpoint in ENDPOINTS
        ),
    }
    return report, hybrid_rows, workload


def _common_success(
    cases: list[dict],
    detector_rows: dict[str, dict],
    llm_rows: dict[str, dict],
    hybrid_rows: list[dict],
) -> dict:
    hybrid_by_id = {row["case_id"]: row for row in hybrid_rows}
    output = {}
    for endpoint in ENDPOINTS:
        selected = [
            case for case in cases
            if case["partition"] == "evaluation"
            and case["labels"][endpoint] in ("present", "absent")
            and detector_rows[case["case_id"]]["methods"][BASELINES[endpoint][0]][endpoint] in ("present", "absent")
            and detector_rows[case["case_id"]]["methods"][BASELINES[endpoint][1]][endpoint] in ("present", "absent")
            and llm_rows[case["case_id"]]["labels"][endpoint] in ("present", "absent")
        ]
        truth = [case["labels"][endpoint] for case in selected]
        output[endpoint] = {
            "calls": len(selected),
            "hybrid": metrics(
                truth,
                [hybrid_by_id[case["case_id"]]["endpoints"][endpoint]["label"] for case in selected],
            ),
            "rules": metrics(
                truth,
                [detector_rows[case["case_id"]]["methods"][BASELINES[endpoint][0]][endpoint] for case in selected],
            ),
            "ml": metrics(
                truth,
                [detector_rows[case["case_id"]]["methods"][BASELINES[endpoint][1]][endpoint] for case in selected],
            ),
            "llm": metrics(
                truth,
                [llm_rows[case["case_id"]]["labels"][endpoint] for case in selected],
            ),
        }
    return output


def main() -> None:
    if PUBLIC.exists() or PRIVATE.exists():
        raise ValueError("PHASE10_HYBRID_ARTIFACT_EXISTS_NO_OVERWRITE")
    benchmark = json.loads(FROZEN.read_text(encoding="utf-8"))
    detector_rows = json.loads(DETECTORS.read_text(encoding="utf-8"))
    llm_dev = _read_llm(LLM_DEV)
    llm_eval = _read_llm(LLM_EVAL)

    development, development_rows, development_workload = _evaluate(
        benchmark["cases"], detector_rows, llm_dev, "development"
    )
    evaluation, evaluation_rows, evaluation_workload = _evaluate(
        benchmark["cases"], detector_rows, llm_eval, "evaluation"
    )
    escalated = {
        (row["case_id"], TASK_FOR_ENDPOINT[endpoint])
        for row in evaluation_rows
        for endpoint, result in row["endpoints"].items()
        if result["escalated"]
    }
    llm_rows = llm_eval
    projected_tokens = Counter()
    projected_cost = 0.0
    cost_complete = True
    for case_id, task in escalated:
        request = llm_rows[case_id]["tasks"][task]
        projected_tokens.update(request.get("usage") or {})
        cost = request.get("estimated_cost_usd")
        if cost is None:
            cost_complete = False
        else:
            projected_cost += cost

    report = {
        "status": "complete",
        "benchmark_sha256": benchmark["sha256"],
        "authorship": "Same independently authored Phase 10 synthetic benchmark; no human-reviewed gold.",
        "selection_policy": (
            "On development-selected base predictions, request the task-specific LLM "
            "when Phase 8 Regex and selected Detoxify/NLI disagree or either is non-binary. "
            "Consensus bypasses the LLM. Invalid/unavailable escalation becomes ambiguous "
            "with human review required."
        ),
        "routing_uses_reference_labels": False,
        "development": {
            "metrics": development,
            "workload": development_workload,
            "escalation_criteria_frozen_before_evaluation": True,
        },
        "evaluation": {
            "cases": 85,
            "class_support": {
                endpoint: dict(Counter(
                    case["labels"][endpoint] for case in benchmark["cases"]
                    if case["partition"] == "evaluation"
                ))
                for endpoint in ENDPOINTS
            },
            "metrics": evaluation,
            "workload": evaluation_workload,
            "unresolved_human_review_cases": sum(
                item["human_review_required"]
                for row in evaluation_rows
                for item in row["endpoints"].values()
            ),
            "common_success_subset": _common_success(
                benchmark["cases"], detector_rows, llm_eval, evaluation_rows
            ),
        },
        "projected_llm_escalation": {
            "requests": len(escalated),
            "prompt_tokens": projected_tokens.get("prompt_tokens"),
            "completion_tokens": projected_tokens.get("completion_tokens"),
            "total_tokens": projected_tokens.get("total_tokens"),
            "estimated_cost_usd": projected_cost if cost_complete else None,
            "cost_basis": (
                "Per-case usage and estimates from the separate standalone LLM run, "
                "restricted to the replayed escalation subset; conditional requests were "
                "not separately executed."
            ),
        },
        "latency": {
            "conditional_hybrid_end_to_end": "not measured; this is a replay of saved predictions",
            "base_candidates_and_standalone_LLM": "reported in the separate Phase 10 comparison report",
        },
        "limitations": [
            "This is a post-hoc replay of immutable saved synthetic predictions, not a separately executed conditional online workflow.",
            "The synthetic benchmark is authored expectation, not independent human gold.",
            "Human review is an explicit unresolved state; it is not counted as negative.",
        ],
    }
    atomic_json(PRIVATE, {"report": report, "records": evaluation_rows})
    atomic_json(PUBLIC, report)
    print(json.dumps({
        "status": report["status"],
        "development_escalation_requests": development_workload["unique_task_requests"],
        "evaluation_escalation_requests": len(escalated),
        "evaluation_end_to_end_detection": {
            endpoint: evaluation[endpoint]["end_to_end_positive_detection_rate"]
            for endpoint in ENDPOINTS
        },
        "unresolved_human_review_cases": report["evaluation"]["unresolved_human_review_cases"],
    }, indent=2))


if __name__ == "__main__":
    main()
